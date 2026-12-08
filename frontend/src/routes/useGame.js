import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { load, remove, save } from "../storage";

// 한국 시간(UTC+9) 기준 오늘 날짜 "2026-12-08". 서버의 날짜 기준과 같다.
export function todayKst() {
  return new Date(Date.now() + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);
}

// 저장된 값이 우리가 기대하는 모양인지 확인한다. 아니면 없는 것으로 친다.
function isValid(game) {
  return (
    game !== null &&
    typeof game === "object" &&
    Number.isInteger(game.gameId) &&
    Array.isArray(game.guesses) &&
    game.guesses.every(
      (g) =>
        g &&
        typeof g.word === "string" &&
        typeof g.similarity === "number" &&
        typeof g.rank === "number" &&
        typeof g.in_list === "boolean" &&
        typeof g.correct === "boolean",
    )
  );
}

/**
 * 한 모드("daily" 오늘의 문제 / "practice" 연습)의 게임 상태.
 * 상태는 localStorage에 저장되어서 새로고침해도 이어진다.
 *  - 오늘의 문제: 날짜별로 따로 저장한다(daily:2026-12-08). 오늘 기록이 있으면 이어 하고, 없으면 새로 시작한다
 *  - 연습: 하나만 저장한다. 기록이 있으면 이어 하고, "새 게임"을 누르면 바뀐다
 */
export default function useGame(mode) {
  const [key] = useState(() => (mode === "daily" ? `daily:${todayKst()}` : "practice"));
  const [game, setGame] = useState(() => {
    const saved = load(key);
    return isValid(saved) ? saved : null;
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const started = useRef(false);

  const gameId = game?.gameId ?? null;
  const guesses = game?.guesses ?? [];
  const finished = guesses.some((g) => g.correct);

  // 상태가 바뀔 때마다 저장한다
  useEffect(() => {
    if (game) save(key, game);
  }, [key, game]);

  async function startNew() {
    setError("");
    setBusy(true);
    try {
      const data = await api("/api/games", {
        method: "POST",
        body: mode === "daily" ? { daily: true } : undefined,
      });
      setGame({ gameId: data.game_id, guesses: [] });
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  // 저장된 게임이 없으면 처음 열 때 한 번 시작한다(StrictMode가 효과를 두 번 돌려도 한 번만)
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (game === null) startNew();
  }, []);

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
      if (e.status === 404) {
        // 서버에 없는 게임(서버 DB를 비웠을 때 등): 저장된 기록을 버리고 새로 시작한다
        remove(key);
        setGame(null);
        setBusy(false);
        await startNew();
        setError("저장해 둔 게임을 서버에서 찾지 못해서 새로 시작했어요");
        return false;
      }
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  return { key, gameId, guesses, finished, busy, error, startNew, guess };
}
