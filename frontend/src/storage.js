// localStorage 읽기·쓰기는 모두 이 파일에서 한다.
// 키에는 접두어와 버전을 붙인다. 저장값이 깨졌거나 버전이 다르면 지우고 없는 것으로 친다.

const PREFIX = "semantle:";
const VERSION = 1;

export function load(key) {
  try {
    const raw = localStorage.getItem(PREFIX + key);
    if (raw === null) return null;

    const saved = JSON.parse(raw);
    if (saved?.version !== VERSION) {
      remove(key);
      return null;
    }
    return saved.value;
  } catch {
    remove(key);
    return null;
  }
}

export function save(key, value) {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify({ version: VERSION, value }));
  } catch {
    // 용량 초과나 저장 금지 환경이면 저장하지 못한다. 게임은 계속할 수 있다
  }
}

export function remove(key) {
  try {
    localStorage.removeItem(PREFIX + key);
  } catch {
    // 무시
  }
}

// prefix로 시작하는 저장 키 목록(접두어 "semantle:"은 뺀 이름)
export function keys(prefix) {
  try {
    const full = PREFIX + prefix;
    const found = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith(full)) found.push(k.slice(PREFIX.length));
    }
    return found;
  } catch {
    return [];
  }
}
