import { useEffect, useRef, useState } from "react";
import GuessList from "./GuessList";
import { HEAT_TEXT, heatOf } from "./heat";
import Mascot from "./Mascot";
import useGame from "./useGame";

function bubbleText({ mode, gameId, latest, count, gaveUp, answer }) {
  const tomorrow = mode === "daily" ? ". 내일 새로운 문제가 나와요" : "";
  if (gaveUp) return `정답은 ‘${answer}’였어요${tomorrow}`;
  if (gameId === null) return "게임을 준비하고 있어요…";
  if (!latest) return "어떤 단어일까요? 하나 넣어 봐요!";
  if (latest.correct) return `정답이에요! ${count}번 만에 맞혔어요${tomorrow}`;
  return `‘${latest.word}’ ${HEAT_TEXT[heatOf(latest)]}`;
}

// "2026-12-08" -> "12월 8일"
function dayLabel(key) {
  const [, month, day] = key.slice(-10).split("-");
  return `${Number(month)}월 ${Number(day)}일`;
}

export default function Play({ mode }) {
  const game = useGame(mode);
  const { key, gameId, guesses, hints, hintsLeft, gaveUp, answer, finished } = game;
  const { busy, hintBusy, error, startNew, guess, askHint, giveUp } = game;
  const [word, setWord] = useState("");
  const inputRef = useRef(null);

  const latest = guesses.at(-1) ?? null;
  // 포기했을 때는 풀이 죽은 얼굴을 보여 준다
  const mood = gaveUp ? "cold" : latest ? heatOf(latest) : "idle";
  const playable = gameId !== null && !finished;

  // 입력할 수 있는 상태가 되면 입력 칸에 커서를 둔다
  useEffect(() => {
    if (!busy && playable) inputRef.current?.focus();
  }, [busy, playable]);

  async function submit(e) {
    e.preventDefault();
    const w = word.trim();
    if (!w) return;
    if (await guess(w)) setWord("");
  }

  async function newGame() {
    if (await startNew()) setWord("");
  }

  function confirmGiveUp() {
    if (window.confirm("정말 포기할까요? 정답을 알려 주고 게임이 끝나요.")) giveUp();
  }

  const placeholder = gaveUp ? "게임이 끝났어요" : finished ? "정답을 맞혔어요!" : "단어를 입력해요";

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
          {bubbleText({ mode, gameId, latest, count: guesses.length, gaveUp, answer })}
        </p>
      </section>

      <form className="kg-form" onSubmit={submit}>
        <input
          ref={inputRef}
          className="kg-input"
          value={word}
          onChange={(e) => setWord(e.target.value)}
          placeholder={placeholder}
          disabled={busy || !playable}
          autoComplete="off"
          aria-label="추측할 단어"
        />
        <button type="submit" className="kg-btn" disabled={busy || !playable || !word.trim()}>
          {busy && gameId !== null ? "찾는 중…" : "맞혀 보기"}
        </button>
      </form>

      <div className="kg-actions">
        <button
          type="button"
          className="kg-btn kg-btn--hint"
          onClick={askHint}
          disabled={!playable || hintBusy || hintsLeft <= 0}
        >
          <i className="bi bi-lightbulb" />{" "}
          {hintBusy ? "생각하는 중…" : hintsLeft > 0 ? `힌트 (남은 ${hintsLeft}번)` : "힌트를 다 썼어요"}
        </button>
        <button
          type="button"
          className="kg-btn kg-btn--ghost"
          onClick={confirmGiveUp}
          disabled={!playable || busy || hintBusy}
        >
          <i className="bi bi-flag" /> 포기
        </button>
      </div>

      {error && (
        <p className="kg-notice" role="alert">
          <i className="bi bi-exclamation-circle" /> {error}
        </p>
      )}

      {hints.length > 0 && (
        <ul className="kg-hints">
          {hints.map((h) => (
            <li key={h.n} className="kg-hint">
              <span className="kg-hint-n">힌트 {h.n}</span>
              <span>{h.hint}</span>
            </li>
          ))}
        </ul>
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
