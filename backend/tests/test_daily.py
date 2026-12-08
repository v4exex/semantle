from datetime import date, datetime, timezone

import pytest

import daily
from helpers import vec
from models import DailyAnswer, Game, WordEmbedding


def start_daily(client):
    return client.post("/api/games", json={"daily": True})


@pytest.fixture
def day(monkeypatch):
    """오늘 날짜를 바꿀 수 있게 한다. day.set(date(...))"""

    class Today:
        value = date(2026, 12, 8)

        def set(self, d):
            self.value = d

    t = Today()
    monkeypatch.setattr(daily, "today_kst", lambda now=None: t.value)
    return t


# ---- 한국 시간 날짜 ----

@pytest.mark.parametrize(
    "utc, expected",
    [
        (datetime(2026, 12, 7, 14, 59, tzinfo=timezone.utc), date(2026, 12, 7)),  # 한국 23:59
        (datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc), date(2026, 12, 8)),  # 한국 자정
        (datetime(2026, 12, 8, 3, 30, tzinfo=timezone.utc), date(2026, 12, 8)),
    ],
)
def test_today_kst_changes_at_korean_midnight(utc, expected):
    assert daily.today_kst(utc) == expected


# ---- 오늘의 문제 ----

def test_daily_games_on_same_day_share_the_answer(client, session, words, day):
    first = start_daily(client).json()
    second = start_daily(client).json()

    assert first["game_id"] != second["game_id"]  # 게임은 사람마다 따로다
    assert first["daily_date"] == second["daily_date"] == "2026-12-08"
    assert session.get(Game, first["game_id"]).answer == session.get(Game, second["game_id"]).answer


def test_daily_answer_is_stored_once_per_day(client, session, words, day):
    start_daily(client)
    start_daily(client)

    stored = session.get(DailyAnswer, date(2026, 12, 8))
    assert stored is not None
    assert session.query(DailyAnswer).count() == 1


def test_daily_answer_differs_each_day_without_repeating(client, session, words, day):
    # 목록 단어가 5개라서, 날마다 안 쓴 단어를 고르면 5일 동안 모두 다르다
    answers = []
    for d in range(1, 6):
        day.set(date(2026, 12, d))
        game_id = start_daily(client).json()["game_id"]
        answers.append(session.get(Game, game_id).answer)

    assert len(set(answers)) == 5


def test_daily_answer_is_never_an_out_of_list_word(client, session, words, day):
    session.add(WordEmbedding(word="백사장", embedding=vec(2, 1), in_list=False))
    session.flush()

    for d in range(1, 6):
        day.set(date(2026, 12, d))
        game_id = start_daily(client).json()["game_id"]
        assert session.get(Game, game_id).answer != "백사장"


def test_daily_game_can_be_played_like_a_normal_game(client, session, words, day, voyage):
    game_id = start_daily(client).json()["game_id"]
    answer = session.get(Game, game_id).answer

    r = client.get("/api/similar", params={"game_id": game_id, "word": answer})

    assert r.json()["correct"] is True
    assert session.get(Game, game_id).finished_at is not None


def test_daily_without_words_returns_503(client, day):
    r = start_daily(client)

    assert r.status_code == 503
    assert "detail" in r.json()


# ---- 연습 게임 ----

def test_practice_game_has_no_daily_date(client, session, words):
    r = client.post("/api/games", json={"daily": False})

    assert r.json()["daily_date"] is None
    assert session.get(Game, r.json()["game_id"]).daily_date is None


def test_practice_game_does_not_create_daily_answer(client, session, words, day):
    client.post("/api/games")

    assert session.query(DailyAnswer).count() == 0
