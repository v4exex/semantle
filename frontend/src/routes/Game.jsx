import { useState } from "react";
import { load, save } from "../storage";
import History from "./History";
import Play from "./Play";
import Ranking from "./Ranking";
import "./game.css";

const TABS = [
  { id: "daily", label: "오늘의 문제" },
  { id: "practice", label: "연습" },
  { id: "ranking", label: "랭킹" },
  { id: "history", label: "내 기록" },
];

export default function Game() {
  const [tab, setTab] = useState(() => {
    const saved = load("mode");
    return TABS.some((t) => t.id === saved) ? saved : "daily";
  });

  function choose(id) {
    setTab(id);
    save("mode", id);
  }

  return (
    <div className="kg-root">
      <main className="kg-wrap">
        <header>
          <h1 className="kg-title">꼬맨틀</h1>
          <p className="kg-sub">정답에 가까운 단어일수록 뜨거워져요</p>
        </header>

        <div className="kg-tabs" role="tablist">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={tab === t.id}
              className="kg-tab"
              onClick={() => choose(t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* 탭이 바뀌면 화면을 새로 만든다. 게임 탭은 그 모드의 저장된 게임을 불러오고, 랭킹은 새로 가져온다 */}
        {(tab === "daily" || tab === "practice") && <Play key={tab} mode={tab} />}
        {tab === "ranking" && <Ranking key="ranking" />}
        {tab === "history" && <History key="history" />}
      </main>
    </div>
  );
}
