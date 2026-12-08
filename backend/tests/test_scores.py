from datetime import date

import pytest

from helpers import WORDS
from models import Game, Hint
from scoring import compute_score


# ---- 점수 계산 (기본 설정: 1000 - 추측×10 - 힌트×50) ----

@pytest.mark.parametrize(
    "guesses, hints, expected",
    [(1, 0, 990), (3, 1, 920), (10, 6, 600), (200, 0, 0), (1, 100, 0)],
)
def test_compute_score(guesses, hints, expected):
    assert compute_score(guesses, hints) == expected


# ---- 도우미 ----

def play(client, session, wrong=2, hints=0, solve=True):
    """오늘의 문제를 시작해서 틀린 단어 wrong개를 넣고, solve면 정답을 맞힌다. 게임을 돌려준다."""
    game_id = client.post("/api/games", json={"daily": True}).json()["game_id"]
    game = session.get(Game, game_id)

    others = [w for w in WORDS if w != game.answer][:wrong]
    for w in others:
        client.get("/api/similar", params={"game_id": game_id, "word": w})
    for n in range(1, hints + 1):
        session.add(Hint(game_id=game_id, n=n, text=f"힌트 {n}"))
    session.flush()
    if solve:
        client.get("/api/similar", params={"game_id": game_id, "word": game.answer})
    return game


def post_score(client, game, nickname="하늘", **extra):
    return client.post("/api/scores", json={"game_id": game.id, "nickname": nickname, **extra})


@pytest.fixture
def ready(words, day, voyage):
    """단어, 오늘 날짜, Voyage 가짜가 준비된 상태."""


# ---- 등록 ----

def test_score_is_computed_from_server_records(client, session, ready):
    game = play(client, session, wrong=2, hints=1)  # 추측 3번(틀린 2 + 정답 1), 힌트 1번

    r = post_score(client, game)

    assert r.status_code == 200
    assert r.json() == {"nickname": "하늘", "score": 920, "guess_count": 3, "hint_count": 1, "rank": 1}


def test_client_cannot_forge_counts(client, session, ready):
    game = play(client, session, wrong=2, hints=1)

    r = post_score(client, game, guess_count=1, hint_count=0, score=9999)  # 보내도 무시된다

    assert r.json()["score"] == 920
    assert r.json()["guess_count"] == 3


def test_nickname_is_trimmed(client, session, ready):
    game = play(client, session)

    assert post_score(client, game, nickname="  하늘  ").json()["nickname"] == "하늘"


@pytest.mark.parametrize("nickname", ["", "   ", "가" * 11])
def test_bad_nickname_is_rejected(client, session, ready, nickname):
    game = play(client, session)

    r = post_score(client, game, nickname=nickname)

    assert r.status_code == 400
    assert "detail" in r.json()


def test_unsolved_game_cannot_be_posted(client, session, ready):
    game = play(client, session, solve=False)

    assert post_score(client, game).status_code == 400


def test_given_up_game_cannot_be_posted(client, session, ready):
    game = play(client, session, wrong=1, solve=False)
    client.post("/api/giveup", json={"game_id": game.id})

    r = post_score(client, game)

    assert r.status_code == 400


def test_practice_game_cannot_be_posted(client, session, ready):
    game_id = client.post("/api/games").json()["game_id"]
    game = session.get(Game, game_id)
    client.get("/api/similar", params={"game_id": game_id, "word": game.answer})

    r = post_score(client, game)

    assert r.status_code == 400
    assert "연습" in r.json()["detail"]


def test_unknown_game_is_404(client, ready):
    r = client.post("/api/scores", json={"game_id": 999999, "nickname": "하늘"})

    assert r.status_code == 404


def test_same_game_cannot_be_posted_twice(client, session, ready):
    game = play(client, session)
    post_score(client, game, nickname="하늘")

    r = post_score(client, game, nickname="바다")

    assert r.status_code == 409


def test_same_nickname_on_same_day_is_rejected(client, session, ready):
    post_score(client, play(client, session), nickname="하늘")

    r = post_score(client, play(client, session), nickname="하늘")

    assert r.status_code == 409
    assert "detail" in r.json()


def test_same_nickname_on_another_day_is_allowed(client, session, ready, day):
    post_score(client, play(client, session), nickname="하늘")
    day.set(date(2026, 12, 9))

    r = post_score(client, play(client, session), nickname="하늘")

    assert r.status_code == 200


# ---- 랭킹 목록 ----

def ranking(client, **params):
    return client.get("/api/scores", params=params)


def test_ranking_is_ordered_by_score_then_fewer_guesses_then_fewer_hints(client, session, ready):
    a = play(client, session, wrong=3, hints=0)  # 추측 4, 힌트 0 -> 960
    b = play(client, session, wrong=1, hints=0)  # 추측 2, 힌트 0 -> 980
    c = play(client, session, wrong=2, hints=1)  # 추측 3, 힌트 1 -> 920
    for game, name in [(a, "가"), (b, "나"), (c, "다")]:
        post_score(client, game, nickname=name)

    items = ranking(client).json()["items"]

    assert [(i["rank"], i["nickname"], i["score"]) for i in items] == [(1, "나", 980), (2, "가", 960), (3, "다", 920)]


def test_ties_share_a_rank_and_earlier_post_comes_first(client, session, ready):
    first = play(client, session, wrong=2)
    second = play(client, session, wrong=2)  # 같은 점수, 같은 횟수
    post_score(client, first, nickname="먼저")
    r = post_score(client, second, nickname="나중")

    items = ranking(client).json()["items"]

    assert r.json()["rank"] == 1  # 같은 점수면 같은 순위
    assert [(i["rank"], i["nickname"]) for i in items] == [(1, "먼저"), (1, "나중")]


def test_post_response_rank_reflects_better_scores(client, session, ready):
    post_score(client, play(client, session, wrong=1), nickname="일등")  # 980

    r = post_score(client, play(client, session, wrong=3), nickname="이등")  # 960

    assert r.json()["rank"] == 2


def test_ranking_defaults_to_today_and_can_pick_a_date(client, session, ready, day):
    post_score(client, play(client, session), nickname="어제")
    day.set(date(2026, 12, 9))
    post_score(client, play(client, session), nickname="오늘")

    today = ranking(client).json()
    yesterday = ranking(client, date="2026-12-08").json()

    assert today["date"] == "2026-12-09"
    assert [i["nickname"] for i in today["items"]] == ["오늘"]
    assert [i["nickname"] for i in yesterday["items"]] == ["어제"]


def test_empty_ranking(client, ready):
    body = ranking(client).json()

    assert body["items"] == []


def test_ranking_shows_only_top_entries(client, session, ready, monkeypatch):
    from config import settings

    monkeypatch.setattr(settings, "RANKING_LIMIT", 2)
    for i, name in enumerate(["가", "나", "다"]):
        post_score(client, play(client, session, wrong=i), nickname=name)

    items = ranking(client).json()["items"]

    assert [i["nickname"] for i in items] == ["가", "나"]
