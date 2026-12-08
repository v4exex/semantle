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
    throw new Error("서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요");
  }

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    // FastAPI의 입력 검증 오류(422)는 detail이 배열이다
    const detail = typeof data?.detail === "string" ? data.detail : "요청을 처리하지 못했어요";
    const error = new Error(detail);
    error.status = res.status; // 호출하는 쪽이 404 같은 상태에 따라 다르게 처리할 수 있다
    throw error;
  }
  return data;
}
