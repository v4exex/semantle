import pytest

from helpers import vec
from models import Game, WordEmbedding


def test_new_game_picks_answer_from_list_and_hides_it(client, session, words):
    r = client.post("/api/games")

    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"game_id", "daily_date"}  # 정답은 없다
    assert body["daily_date"] is None  # 연습 게임
    game = session.get(Game, body["game_id"])
    assert session.get(WordEmbedding, game.answer).in_list is True
    assert game.finished_at is None


def test_new_game_never_picks_out_of_list_word(client, session, words):
    session.add(WordEmbedding(word="백사장", embedding=vec(2, 1), in_list=False))
    session.flush()

    for _ in range(30):
        game_id = client.post("/api/games").json()["game_id"]
        assert session.get(Game, game_id).answer != "백사장"


def test_new_game_without_words_returns_503(client):
    r = client.post("/api/games")

    assert r.status_code == 503
    assert "detail" in r.json()


def test_giveup_returns_answer_and_finishes_game(client, session, game):
    r = client.post("/api/giveup", json={"game_id": game.id})

    assert r.status_code == 200
    assert r.json()["answer"] == "정답"
    assert session.get(Game, game.id).finished_at is not None


def test_giveup_twice_is_rejected(client, game):
    client.post("/api/giveup", json={"game_id": game.id})

    r = client.post("/api/giveup", json={"game_id": game.id})

    assert r.status_code == 400


def test_giveup_unknown_game_is_404(client):
    r = client.post("/api/giveup", json={"game_id": 999999})

    assert r.status_code == 404


def test_giveup_returns_nearest_list_words_in_order(client, game):
    r = client.post("/api/giveup", json={"game_id": game.id})

    nearest = r.json()["nearest"]
    assert [n["word"] for n in nearest] == ["가깝", "중간", "멀다", "반대"]
    assert [n["rank"] for n in nearest] == [1, 2, 3, 4]
    assert nearest[0]["similarity"] == pytest.approx(99.50, abs=0.01)
    assert "정답" not in [n["word"] for n in nearest]  # 정답 자신은 넣지 않는다


def test_giveup_nearest_excludes_out_of_list_words(client, session, game):
    session.add(WordEmbedding(word="백사장", embedding=vec(2, 1), in_list=False))
    session.flush()

    nearest = client.post("/api/giveup", json={"game_id": game.id}).json()["nearest"]

    assert "백사장" not in [n["word"] for n in nearest]
