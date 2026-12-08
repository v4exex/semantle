"""테스트는 개발 DB와 분리된 `<DB 이름>_test` 데이터베이스에서만 돈다. 개발 DB는 건드리지 않는다."""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

import models  # noqa: F401  (테이블을 Base.metadata에 등록)
from config import settings
from database import Base

_dev_url = make_url(settings.DB_URL)
TEST_DB_NAME = f"{_dev_url.database}_test"
_test_url = _dev_url.set(database=TEST_DB_NAME)


@pytest.fixture(scope="session")
def test_engine():
    assert TEST_DB_NAME.endswith("_test")

    # 테스트 DB가 없으면 만든다(서버 기본 DB 'postgres'에 접속해서)
    admin = create_engine(_dev_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": TEST_DB_NAME})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin.dispose()

    engine = create_engine(_test_url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    # 테스트 DB 전용이다(위에서 이름이 _test로 끝나는지 확인). 스키마가 바뀌어도 항상 최신으로 만든다
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(test_engine):
    """테스트가 끝나면 모두 되돌리는 세션. 테스트 DB는 매번 비어 있는 상태로 시작한다."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


# ---- API 테스트용 ----

from fastapi.testclient import TestClient  # noqa: E402

import embedding  # noqa: E402
import hints  # noqa: E402
from deps import get_db  # noqa: E402
from helpers import OUT_OF_LIST, WORDS  # noqa: E402
from main import app  # noqa: E402
from models import Game, WordEmbedding  # noqa: E402


@pytest.fixture
def words(session):
    """정답 하나와 목록 단어 네 개(helpers.WORDS)를 넣는다."""
    for word, v in WORDS.items():
        session.add(WordEmbedding(word=word, embedding=v, in_list=True))
    session.flush()


@pytest.fixture
def game(session, words):
    g = Game(answer="정답")
    session.add(g)
    session.flush()
    return g


@pytest.fixture
def client(session):
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def voyage(monkeypatch):
    """Voyage를 가짜로 바꾼다. 실제로 부르지 않는다. 부른 단어는 voyage.calls에 쌓인다."""

    class Fake:
        calls: list[str] = []
        fail = False

        def __call__(self, word):
            self.calls.append(word)
            if self.fail:
                raise RuntimeError("voyage down")
            return OUT_OF_LIST[word]

    fake = Fake()
    fake.calls = []
    monkeypatch.setattr(embedding, "embed_word", fake)
    return fake


@pytest.fixture
def claude(monkeypatch):
    """Claude를 가짜로 바꾼다. 실제로 부르지 않는다.

    claude.replies에 돌려줄 문장을 차례로 넣고, 받은 인자는 claude.calls에 쌓인다.
    replies를 다 쓰면 마지막 문장을 계속 돌려준다. 예외 객체를 넣으면 그것을 던진다.
    """

    class Fake:
        replies: list = ["좋은 힌트다"]
        calls: list = []

        def __call__(self, answer, neighbors, n, total):
            self.calls.append({"answer": answer, "neighbors": neighbors, "n": n, "total": total})
            reply = self.replies[min(len(self.calls), len(self.replies)) - 1]
            if isinstance(reply, Exception):
                raise reply
            return reply

    fake = Fake()
    fake.calls = []
    monkeypatch.setattr(hints, "ask_claude", fake)
    return fake


@pytest.fixture
def day(monkeypatch):
    """오늘 날짜(한국 시간)를 바꿀 수 있게 한다. day.set(date(...))"""
    import daily
    from datetime import date

    class Today:
        value = date(2026, 12, 8)

        def set(self, d):
            self.value = d

    t = Today()
    monkeypatch.setattr(daily, "today_kst", lambda now=None: t.value)
    return t
