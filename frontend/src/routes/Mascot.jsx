const LABEL = {
  idle: "기다리는 중인 마스코트",
  cold: "차가워서 떨고 있는 마스코트",
  cool: "미지근해서 느긋한 마스코트",
  warm: "따뜻해서 웃는 마스코트",
  hot: "뜨거워서 신난 마스코트",
  win: "정답을 맞혀서 기뻐하는 마스코트",
};

function Eyes({ mood }) {
  if (mood === "win") {
    return (
      <g className="kg-m-line">
        <path d="M37 66 Q44 56 51 66" />
        <path d="M69 66 Q76 56 83 66" />
      </g>
    );
  }
  if (mood === "cold") {
    return (
      <g className="kg-m-line">
        <path d="M38 64 H50" />
        <path d="M70 64 H82" />
      </g>
    );
  }
  const r = mood === "hot" ? 6.5 : 5;
  return (
    <g>
      <circle className="kg-m-eye" cx="44" cy="64" r={r} />
      <circle className="kg-m-eye" cx="76" cy="64" r={r} />
      {mood === "hot" && (
        <>
          <circle fill="#fff" cx="46" cy="62" r="2" />
          <circle fill="#fff" cx="78" cy="62" r="2" />
        </>
      )}
    </g>
  );
}

function Mouth({ mood }) {
  switch (mood) {
    case "cold":
      return <path className="kg-m-line" d="M51 85 Q55.5 80 60 85 T69 85" />;
    case "cool":
      return <path className="kg-m-line" d="M50 80 Q60 90 70 80" />;
    case "warm":
      return <path className="kg-m-line" d="M48 78 Q60 94 72 78" />;
    case "hot":
      return (
        <>
          <path className="kg-m-eye" d="M50 77 Q60 100 70 77Z" />
          <ellipse fill="#ff7fb0" cx="60" cy="90" rx="5" ry="3" />
        </>
      );
    case "win":
      return (
        <>
          <path className="kg-m-eye" d="M46 75 Q60 106 74 75Z" />
          <ellipse fill="#ff7fb0" cx="60" cy="93" rx="7" ry="4" />
        </>
      );
    default:
      return <path className="kg-m-line" d="M52 80 Q60 86 68 80" />;
  }
}

// mood가 바뀔 때마다 key가 바뀌어서 다시 통통 튄다
export default function Mascot({ mood }) {
  return (
    <svg
      key={mood}
      className={`kg-mascot kg-mascot--${mood}`}
      viewBox="0 0 120 112"
      role="img"
      aria-label={LABEL[mood]}
    >
      <circle className="kg-m-body" cx="32" cy="24" r="13" />
      <circle className="kg-m-body" cx="88" cy="24" r="13" />
      <path
        className="kg-m-body"
        d="M60 14 C94 14 112 36 112 66 C112 92 90 106 60 106 C30 106 8 92 8 66 C8 36 26 14 60 14Z"
      />
      <ellipse className="kg-m-cheek" cx="30" cy="78" rx="8" ry="5" />
      <ellipse className="kg-m-cheek" cx="90" cy="78" rx="8" ry="5" />
      <Eyes mood={mood} />
      <Mouth mood={mood} />
      {mood === "cold" && (
        <path className="kg-m-drop" d="M98 40 Q104 49 98 54 Q92 49 98 40Z" />
      )}
      {mood === "win" && (
        <>
          <path className="kg-m-spark" d="M12 14 l2.5 6 6 2.5 -6 2.5 -2.5 6 -2.5 -6 -6 -2.5 6 -2.5z" />
          <path className="kg-m-spark" d="M106 8 l2 4.5 4.5 2 -4.5 2 -2 4.5 -2 -4.5 -4.5 -2 4.5 -2z" />
        </>
      )}
    </svg>
  );
}
