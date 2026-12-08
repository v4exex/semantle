import { useEffect, useState } from "react";
import { api } from "../api";

// "2026-12-08" -> "12월 8일"
function dayLabel(iso) {
  const [, month, day] = iso.split("-");
  return `${Number(month)}월 ${Number(day)}일`;
}

// 오늘(한국 시간) 오늘의 문제 랭킹
export default function Ranking() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    api("/api/scores")
      .then((d) => !cancelled && setData(d))
      .catch((e) => !cancelled && setError(e.message));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <>
      <div className="kg-info">
        <span>{data ? `${dayLabel(data.date)}의 랭킹` : "오늘의 랭킹"}</span>
      </div>

      {error && (
        <p className="kg-notice" role="alert">
          <i className="bi bi-exclamation-circle" /> {error}
        </p>
      )}
      {!data && !error && <p className="kg-empty">불러오는 중이에요…</p>}
      {data && data.items.length === 0 && (
        <p className="kg-empty">아직 아무도 없어요. 오늘의 문제를 맞혀서 첫 번째로 올려 보세요!</p>
      )}

      {data && data.items.length > 0 && (
        <ol className="kg-board">
          {data.items.map((item) => (
            <li key={`${item.rank}-${item.nickname}`} className="kg-board-row">
              <span className={`kg-medal kg-medal--${Math.min(item.rank, 4)}`}>{item.rank}</span>
              <span className="kg-board-name">{item.nickname}</span>
              <span className="kg-board-detail">
                추측 {item.guess_count} / 힌트 {item.hint_count}
              </span>
              <span className="kg-board-score">{item.score}점</span>
            </li>
          ))}
        </ol>
      )}
    </>
  );
}
