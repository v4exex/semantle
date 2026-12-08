import { useEffect, useRef, useState } from "react";
import GuessList from "./GuessList";
import { HEAT_TEXT, heatOf } from "./heat";
import Mascot from "./Mascot";
import useGame from "./useGame";

function bubbleText({ mode, gameId, latest, count }) {
  if (gameId === null) return "게임을 준비하고 있어요…";
  if (!latest) return "어떤 단어일까요? 하나 넣어 봐요!";
  if (latest.correct) {
    const base = `정답이에요! ${count}번 만에 맞혔어요`;
    return mode === "daily" ? `${base}. 내일 새로운 문제가 나와요` : base;
  }
  return `‘${latest.word}’ ${HEAT_TEXT[heatOf(latest)]}`;
}

// "2026-12-08" -> "12월 8일"
function dayLabel(key) {
  const [, month, day] = key.slice(-10).split("-");
  return `${Number(month)}월 ${Number(day)}일`;
}

export default function Play({ mode }) {
  const { key, gameId, guesses, finished, busy, error, startNew, guess } = useGame(mode);
  const [word, setWord] = useState("");
  const inputRef = useRef(null);

  const latest = guesses.at(-1) ?? null;
  const mood = latest ? heatOf(latest) : "idle";

  // 입력할 수 있는 상태가 되면 입력 칸에 커서를 둔다
  useEffect(() => {
    if (!busy && !finished && gameId !== null) inputRef.current?.focus();
  }, [busy, finished, gameId]);

  async function submit(e) {
    e.preventDefault();
    const w = word.trim();
    if (!w) return;
    if (await guess(w)) setWord("");
  }

  async function newGame() {
    if (await startNew()) setWord("");
  }

  return (
    <>
      <div className="kg-info">
        <span>
          {mode === "daily" ? `${dayLabel(key)}의 문제` : "연습 게임은 판마다 정답이 달라요"}
        </span>
        {mode === "practice" && (
          <button type="button" className="kg-btn kg-btn--ghost" onClick={newGame} disabled={busy}>
            <i className="bi bi-arrow-repeat" /> 새 게임
          </button>
        )}
        {gameId === null && !busy && mode === "daily" && (
          <button type="button" className="kg-btn kg-btn--ghost" onClick={newGame}>
            <i className="bi bi-arrow-repeat" /> 다시 시도
          </button>
        )}
      </div>

      <section className="kg-stage">
        <Mascot mood={mood} />
        <p className="kg-bubble" aria-live="polite">
          {bubbleText({ mode, gameId, latest, count: guesses.length })}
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
    </>
  );
}
