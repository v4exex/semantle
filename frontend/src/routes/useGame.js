import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { load, remove, save } from "../storage";

// 한 게임에서 쓸 수 있는 힌트 횟수. 서버 설정(HINT_RANKS의 길이)과 맞춘다.
export const HINT_TOTAL = 6;

// 한국 시간(UTC+9) 기준 오늘 날짜 "2026-12-08". 서버의 날짜 기준과 같다.
export function todayKst() {
  return new Date(Date.now() + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);
}

function emptyGame(gameId) {
  return { gameId, guesses: [], hints: [], gaveUp: false, answer: null, nearest: null, registered: null };
}

// 저장된 값을 게임 상태로 바꾼다. 기대한 모양이 아니면 없는 것(null)으로 친다.
// 예전 버전이 저장한 값에 없는 항목(hints 등)은 기본값으로 채운다.
export function normalizeGame(saved) {
  if (saved === null || typeof saved !== "object") return null;
  if (!Number.isInteger(saved.gameId) || !Array.isArray(saved.guesses)) return null;

  const guessesOk = saved.guesses.every(
    (g) =>
      g &&
      typeof g.word === "string" &&
      typeof g.similarity === "number" &&
      typeof g.rank === "number" &&
      typeof g.in_list === "boolean" &&
      typeof g.correct === "boolean",
  );
  if (!guessesOk) return null;

  const hints = Array.isArray(saved.hints)
    ? saved.hints.filter((h) => h && Number.isInteger(h.n) && typeof h.hint === "string")
    : [];

  const nearest = Array.isArray(saved.nearest)
    ? saved.nearest.filter(
        (n) => n && typeof n.word === "string" && typeof n.similarity === "number" && Number.isInteger(n.rank),
      )
    : null;
  const r = saved.registered;
  const registered =
    r && typeof r.nickname === "string" && typeof r.score === "number" && Number.isInteger(r.rank) ? r : null;

  return {
    gameId: saved.gameId,
    guesses: saved.guesses,
    hints,
    gaveUp: saved.gaveUp === true,
    answer: typeof saved.answer === "string" ? saved.answer : null,
    nearest,
    registered,
  };
}

/**
 * 한 모드("daily" 오늘의 문제 / "practice" 연습)의 게임 상태.
 * 상태는 localStorage에 저장되어서 새로고침해도 이어진다.
 *  - 오늘의 문제: 날짜별로 따로 저장한다(daily:2026-12-08). 오늘 기록이 있으면 이어 하고, 없으면 새로 시작한다
 *  - 연습: 하나만 저장한다. 기록이 있으면 이어 하고, "새 게임"을 누르면 바뀐다
 * 저장하는 것: game_id, 추측 기록, 받은 힌트, 포기 여부와 공개된 정답, 가까운 단어, 랭킹 등록 결과
 */
export default function useGame(mode) {
  const [key] = useState(() => (mode === "daily" ? `daily:${todayKst()}` : "practice"));
  const [saved] = useState(() => normalizeGame(load(key)));
  const [game, setGame] = useState(saved);
  const [error, setError] = useState("");
  // 저장된 게임이 없으면 곧바로 새 게임을 만들러 가므로 처음부터 바쁜 상태다
  const [busy, setBusy] = useState(saved === null);
  const [hintBusy, setHintBusy] = useState(false);
  const [registerBusy, setRegisterBusy] = useState(false);
  const started = useRef(false);

  const gameId = game?.gameId ?? null;
  const guesses = game?.guesses ?? [];
  const hints = game?.hints ?? [];
  const gaveUp = game?.gaveUp ?? false;
  const answer = game?.answer ?? null;
  const nearest = game?.nearest ?? null;
  const registered = game?.registered ?? null;
  const solved = guesses.some((g) => g.correct);
  const finished = gaveUp || solved;
  const hintsLeft = HINT_TOTAL - hints.length;

  // 상태가 바뀔 때마다 저장한다
  useEffect(() => {
    if (game) save(key, game);
  }, [key, game]);

  // 서버에 새 게임을 만들어 달라고 요청한다(상태 표시는 부르는 쪽이 한다)
  async function create() {
    try {
      const data = await api("/api/games", {
        method: "POST",
        body: mode === "daily" ? { daily: true } : undefined,
      });
      setGame(emptyGame(data.game_id));
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function startNew() {
    setError("");
    setBusy(true);
    return create();
  }

  // 저장된 게임이 없으면 처음 열 때 한 번 시작한다(StrictMode가 효과를 두 번 돌려도 한 번만)
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (saved === null) create();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 서버에 없는 게임(서버 DB를 비웠을 때 등)이면 저장된 기록을 버리고 새로 시작한다. 처리했으면 true
  async function recoverIfMissing(e) {
    if (e.status !== 404) return false;
    remove(key);
    setGame(null);
    await startNew();
    setError("저장해 둔 게임을 서버에서 찾지 못해서 새로 시작했어요");
    return true;
  }

  // word를 추측한다. 성공하면 true
  async function guess(word) {
    if (busy || finished || gameId === null) return false;
    if (guesses.some((g) => g.word === word)) {
      setError("이미 넣어 본 단어예요");
      return false;
    }

    setError("");
    setBusy(true);
    try {
      const data = await api(`/api/similar?game_id=${gameId}&word=${encodeURIComponent(word)}`);
      setGame((prev) => ({ ...prev, guesses: [...prev.guesses, data] }));
      return true;
    } catch (e) {
      if (!(await recoverIfMissing(e))) setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  // 다음 힌트를 받는다. 이미 받은 힌트는 저장된 문장을 그대로 보여 주므로 다시 요청하지 않는다.
  // 서버가 실패하면 저장하지 않아서 횟수가 줄지 않는다.
  async function askHint() {
    if (hintBusy || finished || gameId === null || hintsLeft <= 0) return false;
    const n = hints.length + 1;

    setError("");
    setHintBusy(true);
    try {
      const data = await api("/api/hint", { method: "POST", body: { game_id: gameId, n } });
      setGame((prev) =>
        prev.hints.some((h) => h.n === n)
          ? prev
          : { ...prev, hints: [...prev.hints, { n: data.n, hint: data.hint }] },
      );
      return true;
    } catch (e) {
      if (!(await recoverIfMissing(e))) setError(e.message);
      return false;
    } finally {
      setHintBusy(false);
    }
  }

  // 포기한다. 서버가 정답을 알려 주고 게임이 끝난다.
  async function giveUp() {
    if (busy || hintBusy || finished || gameId === null) return false;

    setError("");
    setBusy(true);
    try {
      const data = await api("/api/giveup", { method: "POST", body: { game_id: gameId } });
      setGame((prev) => ({ ...prev, gaveUp: true, answer: data.answer, nearest: data.nearest }));
      return true;
    } catch (e) {
      if (!(await recoverIfMissing(e))) setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  // 오늘의 문제를 맞힌 게임을 랭킹에 올린다. 점수는 서버가 저장해 둔 기록으로 계산한다.
  async function register(nickname) {
    if (registerBusy || !solved || registered || gameId === null) return false;

    setError("");
    setRegisterBusy(true);
    try {
      const data = await api("/api/scores", { method: "POST", body: { game_id: gameId, nickname } });
      setGame((prev) => ({ ...prev, registered: data }));
      return true;
    } catch (e) {
      if (!(await recoverIfMissing(e))) setError(e.message);
      return false;
    } finally {
      setRegisterBusy(false);
    }
  }

  return {
    key,
    gameId,
    guesses,
    hints,
    hintsLeft,
    gaveUp,
    answer,
    nearest,
    registered,
    solved,
    finished,
    busy,
    hintBusy,
    registerBusy,
    error,
    startNew,
    guess,
    askHint,
    giveUp,
    register,
  };
}
