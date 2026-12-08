import { useState } from "react";
import { load, save } from "../storage";
import Play from "./Play";
import "./game.css";

const MODES = [
  { id: "daily", label: "오늘의 문제" },
  { id: "practice", label: "연습" },
];

export default function Game() {
  const [mode, setMode] = useState(() => {
    const saved = load("mode");
    return MODES.some((m) => m.id === saved) ? saved : "daily";
  });

  function choose(id) {
    setMode(id);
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
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              role="tab"
              aria-selected={mode === m.id}
              className="kg-tab"
              onClick={() => choose(m.id)}
            >
              {m.label}
            </button>
          ))}
        </div>

        {/* 모드가 바뀌면 화면을 새로 만들어서 그 모드의 저장된 게임을 불러온다 */}
        <Play key={mode} mode={mode} />
      </main>
    </div>
  );
}
