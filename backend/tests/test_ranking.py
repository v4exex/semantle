import pytest

from helpers import WORDS, vec
from models import WordEmbedding
from ranking import measure


def test_answer_is_rank_zero_and_100(session, words):
    m = measure(session, "정답", "정답")

    assert (m.similarity, m.rank) == (100.0, 0)


@pytest.mark.parametrize(
    "word, similarity, rank",
    [("가깝", 99.50, 1), ("중간", 70.71, 2), ("멀다", 0.0, 3), ("반대", -100.0, 4)],
)
def test_list_word_similarity_and_rank(session, words, word, similarity, rank):
    m = measure(session, "정답", word)

    assert m.similarity == pytest.approx(similarity, abs=0.01)
    assert m.rank == rank
    assert m.in_list is True


def test_unknown_word_returns_none(session, words):
    assert measure(session, "정답", "없는단어") is None


def test_out_of_list_word_gets_rank_where_it_would_fit(session, words):
    session.add(WordEmbedding(word="백사장", embedding=vec(2, 1), in_list=False))
    session.flush()

    m = measure(session, "정답", "백사장")

    # 가깝(99.50)만 89.44보다 가깝다 -> 1 + 1 = 2위
    assert m.similarity == pytest.approx(89.44, abs=0.01)
    assert m.rank == 2
    assert m.in_list is False


def test_out_of_list_word_does_not_change_list_word_ranks(session, words):
    before = {w: measure(session, "정답", w).rank for w in WORDS}

    # 중간(70.71)보다 가까운 목록 밖 단어를 두 개 넣는다
    session.add(WordEmbedding(word="밖하나", embedding=vec(2, 1), in_list=False))
    session.add(WordEmbedding(word="밖둘", embedding=vec(5, 1), in_list=False))
    session.flush()

    after = {w: measure(session, "정답", w).rank for w in WORDS}
    assert after == before
