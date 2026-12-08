import { heatOf } from "./heat";

// 유사도가 높은 순으로 보여 준다. 유사도만큼 막대가 채워진다.
export default function GuessList({ guesses, latestWord }) {
  const sorted = [...guesses].sort((a, b) => b.similarity - a.similarity);

  return (
    <ol className="kg-list">
      {sorted.map((g) => {
        const width = Math.max(0, Math.min(100, g.similarity));
        const isLatest = g.word === latestWord;
        return (
          <li
            key={g.word}
            className={`kg-row kg-row--${heatOf(g)}${isLatest ? " kg-row--latest" : ""}`}
            style={{ "--w": `${width}%` }}
          >
            {isLatest && <span className="kg-tag">방금</span>}
            <span className="kg-word">{g.word}</span>
            <span className="kg-rank">
              {g.correct ? "정답" : `${g.rank}위`}
              {!g.in_list && <small className="kg-outlist"> (목록없음)</small>}
            </span>
            <span className="kg-sim">{g.similarity.toFixed(2)}</span>
          </li>
        );
      })}
    </ol>
  );
}
