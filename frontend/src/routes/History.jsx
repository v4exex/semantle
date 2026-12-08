import { keys, load } from "../storage";
import { normalizeGame } from "./useGame";

// "2026-12-08" -> "12월 8일"
function dayLabel(iso) {
  const [, month, day] = iso.split("-");
  return `${Number(month)}월 ${Number(day)}일`;
}

// 이 브라우저에 저장된 오늘의 문제 기록을 날짜 순(최근이 위)으로 보여 준다.
function readRecords() {
  return keys("daily:")
    .map((key) => {
      const game = normalizeGame(load(key));
      if (!game) return null;

      const solvedGuess = game.guesses.find((g) => g.correct);
      const status = solvedGuess ? "solved" : game.gaveUp ? "gaveUp" : "playing";
      return {
        date: key.slice("daily:".length),
        status,
        word: solvedGuess?.word ?? game.answer,
        guesses: game.guesses.length,
        hints: game.hints.length,
        registered: game.registered,
      };
    })
    .filter(Boolean)
    .sort((a, b) => b.date.localeCompare(a.date));
}

const STATUS_TEXT = {
  solved: (r) => `${r.guesses}번 만에 맞혔어요`,
  gaveUp: () => "포기했어요",
  playing: () => "아직 푸는 중이에요",
};

export default function History() {
  const records = readRecords();

  return (
    <>
      <div className="kg-info">
        <span>이 브라우저에 남은 오늘의 문제 기록</span>
      </div>

      {records.length === 0 && <p className="kg-empty">아직 기록이 없어요. 오늘의 문제부터 풀어 봐요!</p>}

      <ul className="kg-history">
        {records.map((r) => (
          <li key={r.date} className={`kg-history-row kg-history-row--${r.status}`}>
            <span className="kg-history-date">{dayLabel(r.date)}</span>
            <span className="kg-history-body">
              {r.word && r.status !== "playing" && <strong className="kg-history-word">{r.word}</strong>}
              <span>{STATUS_TEXT[r.status](r)}</span>
              <span className="kg-history-meta">
                추측 {r.guesses}번 / 힌트 {r.hints}번
                {r.registered && ` / ${r.registered.score}점, ${r.registered.rank}위`}
              </span>
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}
