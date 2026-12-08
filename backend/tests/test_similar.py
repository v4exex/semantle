import pytest

from models import Game, Guess, WordEmbedding


def guess(client, game, word):
    return client.get("/api/similar", params={"game_id": game.id, "word": word})


def test_list_word_returns_similarity_rank_and_in_list(client, game, voyage):
    r = guess(client, game, "중간")

    assert r.status_code == 200
    body = r.json()
    assert body["word"] == "중간"
    assert body["similarity"] == pytest.approx(70.71, abs=0.01)
    assert body["rank"] == 2
    assert body["in_list"] is True
    assert body["correct"] is False
    assert voyage.calls == []  # 목록 단어는 Voyage를 부르지 않는다


def test_correct_answer_is_100_rank_0_and_finishes_game(client, session, game, voyage):
    r = guess(client, game, "정답")

    assert r.json() == {"word": "정답", "similarity": 100.0, "rank": 0, "in_list": True, "correct": True}
    assert session.get(Game, game.id).finished_at is not None
    assert guess(client, game, "가깝").status_code == 400  # 끝난 게임


def other_game(session):
    g = Game(answer="정답")
    session.add(g)
    session.flush()
    return g


def test_out_of_list_word_calls_voyage_once_and_is_cached(client, session, game, voyage):
    first = guess(client, game, "백사장").json()
    second = guess(client, other_game(session), "백사장").json()  # 다른 게임에서 같은 단어

    assert first == second
    assert first["in_list"] is False
    assert first["similarity"] == pytest.approx(89.44, abs=0.01)
    assert first["rank"] == 2  # 가깝(99.50)만 더 가깝다
    assert voyage.calls == ["백사장"]  # 두 번째는 저장된 벡터를 쓴다
    assert session.get(WordEmbedding, "백사장").in_list is False


def test_out_of_list_word_does_not_change_list_word_rank(client, session, game, voyage):
    before = guess(client, game, "중간").json()["rank"]

    guess(client, game, "백사장")  # 중간보다 가까운 목록 밖 단어

    assert guess(client, other_game(session), "중간").json()["rank"] == before == 2


def test_voyage_failure_returns_detail_and_stores_nothing(client, session, game, voyage):
    voyage.fail = True

    r = guess(client, game, "백사장")

    assert r.status_code == 502
    assert "detail" in r.json()
    assert session.get(WordEmbedding, "백사장") is None


@pytest.mark.parametrize("word", ["", "   "])
def test_empty_word_is_rejected(client, game, voyage, word):
    r = guess(client, game, word)

    assert r.status_code == 400
    assert voyage.calls == []


@pytest.mark.parametrize("word", ["abc", "바다1", "ㅋㅋ", "바다 파도", "가나다라마바사아자차카"])
def test_non_hangul_or_too_long_is_rejected_without_voyage(client, game, voyage, word):
    r = guess(client, game, word)

    assert r.status_code == 400
    assert voyage.calls == []


def test_unknown_game_is_404(client, words, voyage):
    r = client.get("/api/similar", params={"game_id": 999999, "word": "중간"})

    assert r.status_code == 404


def test_guess_after_giveup_is_rejected(client, game, voyage):
    client.post("/api/giveup", json={"game_id": game.id})

    assert guess(client, game, "중간").status_code == 400


# ---- 서버가 추측을 저장한다 ----

def test_guess_is_saved(client, session, game, voyage):
    guess(client, game, "중간")
    guess(client, game, "멀다")

    saved = [g.word for g in session.query(Guess).filter_by(game_id=game.id).order_by(Guess.id)]
    assert saved == ["중간", "멀다"]


def test_same_word_twice_is_rejected_by_the_server(client, session, game, voyage):
    guess(client, game, "백사장")

    r = guess(client, game, "백사장")

    assert r.status_code == 400
    assert "detail" in r.json()
    assert voyage.calls == ["백사장"]  # 두 번째는 Voyage도 부르지 않는다
    assert session.query(Guess).filter_by(game_id=game.id).count() == 1


def test_same_word_is_allowed_in_another_game(client, session, game, voyage):
    guess(client, game, "중간")

    assert guess(client, other_game(session), "중간").status_code == 200


def test_rejected_input_is_not_saved(client, session, game, voyage):
    guess(client, game, "abc")

    assert session.query(Guess).filter_by(game_id=game.id).count() == 0
