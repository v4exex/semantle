const BASE_URL = "http://localhost:8000";

// 서버 요청은 모두 이 함수로 한다. 실패하면 서버가 준 detail을 오류 메시지로 던진다.
export async function api(path, options = {}) {
  const { body, headers, ...rest } = options;

  let res;
  try {
    res = await fetch(BASE_URL + path, {
      ...rest,
      headers: { ...(body !== undefined && { "Content-Type": "application/json" }), ...headers },
      body: body !== undefined && typeof body !== "string" ? JSON.stringify(body) : body,
    });
  } catch {
    throw new Error("서버에 연결할 수 없다");
  }

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    // FastAPI의 입력 검증 오류(422)는 detail이 배열이다
    const detail = typeof data?.detail === "string" ? data.detail : "요청을 처리하지 못했다";
    throw new Error(detail);
  }
  return data;
}
