# Korean Semantle

숨겨 둔 단어 하나를 맞히는 게임. 단어를 넣으면 정답과의 유사도와 순위를 보여 준다. 로그인은 없다.
무엇을 만들지는 `spec/semantle.md`가 정한다. 스펙과 다르게 만들어야 할 것 같으면 먼저 묻는다.


## 데이터 (`data/`)

- `data/word_vectors.json`: 단어 3,035개와 벡터. `[{"word": "바다", "embedding": [...]}, ...]` (voyage-4-lite, 1024차원, `input_type='document'`)
- `data/words.txt`: 같은 단어 목록. 한 줄에 하나
- 이 파일은 원본이다. `seed.py`가 DB `word_embeddings`에 `in_list = true`로 적재하고, 서버는 실행 중에 DB의 벡터를 쓴다
- 목록에 있는 단어는 Voyage를 다시 부르지 않는다
- 목록에 없는 단어만 Voyage로 임베딩해 `word_embeddings`에 `in_list = false`로 저장한다. 같은 `model`·`input_type`을 쓴다
- 순위·정답 선택·힌트는 `in_list = true`인 단어만 대상으로 한다
- `data/` 파일은 수정하지 않는다(읽기 전용). 파일이 크므로(26MB) 통째로 출력하지 않는다

## 구조

```
backend/    FastAPI · SQLAlchemy · Alembic · PostgreSQL(psycopg) · pytest, 패키지는 uv
  main.py  config.py  database.py  models.py  schemas.py  deps.py
  routers/  seed.py  tests/
frontend/   React(Vite) · react-router · Bootstrap 5 · bootstrap-icons
  src/routes/  src/api.js
data/       단어 목록과 벡터
spec/       semantle.md
```

### 서버 `backend/`

- 파일은 `backend/` 바로 아래에 둔다. `app/` 같은 폴더를 만들지 않는다
- 설정은 `config.py`의 `Settings`(pydantic-settings)가 `backend/.env`에서 읽는다
  - `DB_URL`은 사용자가 만들어 둔다. 값을 바꾸거나 새로 만들지 않는다
  - `VOYAGE_API_KEY`, `ANTHROPIC_API_KEY`도 `.env`에 있다. 코드·로그·커밋에 값을 쓰지 않는다
- 모든 주소는 `/api/`로 시작한다
- CORS는 `http://localhost:5173`만 허용한다
- 스키마 변경은 Alembic 마이그레이션으로 한다. DB를 손으로 고치지 않는다
- 시드(`seed.py`)는 `data/word_vectors.json`을 읽어 `word_embeddings`에 채운다. 여러 번 돌려도 중복되지 않게 한다
- DB는 pgvector 이미지(`compose.yaml`, 호스트 포트 5434)다. `vector` 확장은 마이그레이션에서 켠다
- 테이블은 `games`, `guesses`, `hints`, `daily_answers`, `word_embeddings`, `scores`다. 날짜는 한국 시간(UTC+9) 기준이다. 컬럼은 `spec/semantle.md`의 "DB 테이블"을 따른다
- 의존성은 `fastapi[standard]`를 쓴다

### 프론트 `frontend/`

- 화면 파일은 `src/routes/`에 둔다
- 서버 요청은 `src/api.js`의 `api(path, options)` 한 곳에서만 한다. 컴포넌트에서 `fetch`를 직접 부르지 않는다
  - `http://localhost:8000`을 앞에 붙여 `fetch`하고, 실패하면 응답의 `detail`을 오류로 던진다(insta와 같은 모양)
- 스타일은 Bootstrap 5 클래스와 bootstrap-icons를 쓴다. CSS 파일은 꼭 필요할 때만 만든다

### 게임 상태 저장

- 로그인이 없으므로 추측 기록·통계·포기 여부 같은 게임 상태는 브라우저 `localStorage`에 저장한다. 쿠키는 쓰지 않는다
- 게임 진행(입력한 단어, 받은 힌트)은 서버도 DB에 저장한다(`guesses`, `hints`). 중복 입력, 힌트 순서·횟수, 점수는 서버 기록으로 판단하고 프론트가 보내는 횟수는 믿지 않는다. `localStorage`는 화면을 이어 하기 위한 용도다
- `localStorage` 읽기·쓰기는 한 곳(예: `src/storage.js`)에 모은다. 키에는 `semantle:` 접두어와 버전을 붙이고, 저장값이 깨졌거나 버전이 다르면 비우고 새로 시작한다
- 진행 중인 게임(`game_id`, 추측 기록, 힌트)을 저장해 새로고침해도 이어 한다. 새 게임을 시작하면 새 `game_id`로 바꾼다

## 명령

```bash
# 서버 (backend/에서)
uv sync
uv run alembic upgrade head
uv run python seed.py
uv run fastapi dev              # http://localhost:8000
uv run pytest                   # 서버 테스트

# 프론트 (frontend/에서)
npm install
npm run dev                     # http://localhost:5173
npm run build
```

## 테스트

- 프론트는 테스트를 만들지 않는다(직접 눌러 보며 확인). `npm run lint`와 `npm run build`가 통과하는지만 본다
- 서버 기능을 만들거나 고치면 `backend/tests/`에 pytest 테스트를 함께 만든다
- 스펙의 "확인할 것"과 "막을 것"(빈 값, 이미 입력한 값, 단어장에 없는 값)마다 테스트가 하나 이상 있어야 한다
- 테스트에서 Voyage·Anthropic을 실제로 부르지 않는다. 가짜(mock)로 바꾼다
- 유사도·순위 계산은 작은 벡터를 직접 만들어 손으로 계산한 값과 비교한다
- 끝났다고 말하기 전에 `uv run pytest`를 돌려 결과를 확인한다
- **테스트가 실패하면 코드를 고친다. 테스트나 기대값을 고쳐서 통과시키지 않는다.** 테스트가 틀렸다고 생각되면 이유를 말하고 먼저 묻는다

## 하지 말 것

- `.env`, API 키를 커밋하거나 출력하지 않는다
- `data/`를 수정하지 않는다
- 정답을 API 응답, 로그, 힌트에 드러내지 않는다(맞혔거나 포기했을 때만 공개)
- 요청하지 않은 기능(로그인, 사용자 계정, 선택 기능 등)을 더하지 않는다
- 시킨 범위 밖의 파일을 고치지 않는다. 커밋·푸시는 요청받았을 때만 한다
