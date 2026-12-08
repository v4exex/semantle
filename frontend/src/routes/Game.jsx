import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import GuessList from "./GuessList";
import { HEAT_TEXT, heatOf } from "./heat";
import Mascot from "./Mascot";
import "./game.css";

function bubbleText({ gameId, latest, count }) {
  if (gameId === null) return "게임을 준비하고 있어요…";
  if (!latest) return "어떤 단어일까요? 하나 넣어 봐요!";
  if (latest.correct) return `정답이에요! ${count}번 만에 맞혔어요`;
  return `‘${latest.word}’ ${HEAT_TEXT[heatOf(latest)]}`;
}

export default function Game() {
  const [gameId, setGameId] = useState(null);
  const [guesses, setGuesses] = useState([]); // 입력한 순서대로
  const [word, setWord] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const inputRef = useRef(null);
  const started = useRef(false);

  const latest = guesses.at(-1) ?? null;
  const finished = guesses.some((g) => g.correct);
  const mood = latest ? heatOf(latest) : "idle";

  async function startGame() {
    setError("");
    setBusy(true);
    setGameId(null);
    setGuesses([]);
    setWord("");
    try {
      const data = await api("/api/games", { method: "POST" });
      setGameId(data.game_id);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  // 처음 열면 새 게임을 시작한다(StrictMode가 효과를 두 번 돌려도 한 번만 만든다)
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    startGame();
  }, []);

  // 입력할 수 있는 상태가 되면 입력 칸에 커서를 둔다
  useEffect(() => {
    if (!busy && !finished && gameId !== null) inputRef.current?.focus();
  }, [busy, finished, gameId]);

  async function submit(e) {
    e.preventDefault();
    const w = word.trim();
    if (!w || busy || finished || gameId === null) return;
    if (guesses.some((g) => g.word === w)) {
      setError("이미 넣어 본 단어예요");
      return;
    }

    setError("");
    setBusy(true);
    try {
      const data = await api(`/api/similar?game_id=${gameId}&word=${encodeURIComponent(w)}`);
      setGuesses((prev) => [...prev, data]);
      setWord("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="kg-root">
      <main className="kg-wrap">
        <header className="kg-head">
          <div>
            <h1 className="kg-title">꼬맨틀</h1>
            <p className="kg-sub">정답에 가까운 단어일수록 뜨거워져요</p>
          </div>
          <button type="button" className="kg-btn kg-btn--ghost" onClick={startGame} disabled={busy}>
            <i className="bi bi-arrow-repeat" /> 새 게임
          </button>
        </header>

        <section className="kg-stage">
          <Mascot mood={mood} />
          <p className="kg-bubble" aria-live="polite">
            {bubbleText({ gameId, latest, count: guesses.length })}
          </p>
        </section>

        <form className="kg-form" onSubmit={submit}>
          <input
            ref={inputRef}
            className="kg-input"
            value={word}
            onChange={(e) => setWord(e.target.value)}
            placeholder={finished ? "정답을 맞혔어요!" : "단어를 입력해요"}
            disabled={busy || finished || gameId === null}
            autoComplete="off"
            aria-label="추측할 단어"
          />
          <button
            type="submit"
            className="kg-btn"
            disabled={busy || finished || gameId === null || !word.trim()}
          >
            맞혀 보기
          </button>
        </form>

        {error && (
          <p className="kg-notice" role="alert">
            <i className="bi bi-exclamation-circle" /> {error}
          </p>
        )}

        {guesses.length > 0 && (
          <>
            <p className="kg-count">추측 {guesses.length}번</p>
            <GuessList guesses={guesses} latestWord={latest?.word} />
          </>
        )}
      </main>
    </div>
  );
}
