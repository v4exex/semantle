// 추측이 정답에 얼마나 가까운지를 온도로 나눈다. 순위는 단어 목록(약 3,000개) 기준이다.
// 마스코트의 표정과 기록 막대의 색이 모두 이 값을 쓴다.

export function heatOf(guess) {
  if (guess.correct) return "win";
  if (guess.rank <= 10) return "hot";
  if (guess.rank <= 100) return "warm";
  if (guess.rank <= 500) return "cool";
  return "cold";
}

export const HEAT_TEXT = {
  hot: "엄청 뜨거워요!",
  warm: "따뜻해요",
  cool: "조금 미지근해요",
  cold: "아직 차가워요",
};
