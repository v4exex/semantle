import pytest

from models import EMBEDDING_DIM, WordEmbedding
from ranking import measure


def vec(x: float, y: float) -> list[float]:
    """2차원 방향만 중요하다. 나머지 차원은 0."""
    return [x, y] + [0.0] * (EMBEDDING_DIM - 2)


# 정답 (1, 0)과의 코사인 유사도를 손으로 계산한 값
#   가깝 (1, 0.1) -> 1/sqrt(1.01) = 0.99504 -> 99.50
#   중간 (1, 1)   -> 1/sqrt(2)    = 0.70711 -> 70.71
#   멀다 (0, 1)   -> 0                      -> 0.0
#   반대 (-1, 0)  -> -1                     -> -100.0
#   중간2 (2, 1)  -> 2/sqrt(5)    = 0.89443 -> 89.44  (목록 밖 단어로 쓴다)
WORDS = {
    "정답": vec(1, 0),
    "가깝": vec(1, 0.1),
    "중간": vec(1, 1),
    "멀다": vec(0, 1),
    "반대": vec(-1, 0),
}


@pytest.fixture
def words(session):
    for word, v in WORDS.items():
        session.add(WordEmbedding(word=word, embedding=v, in_list=True))
    session.flush()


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
    session.add(WordEmbedding(word="중간2", embedding=vec(2, 1), in_list=False))
    session.flush()

    m = measure(session, "정답", "중간2")

    # 가깝(99.50)만 89.44보다 가깝다 -> 1 + 1 = 2위
    assert m.similarity == pytest.approx(89.44, abs=0.01)
    assert m.rank == 2
    assert m.in_list is False


def test_out_of_list_word_does_not_change_list_word_ranks(session, words):
    before = {w: measure(session, "정답", w).rank for w in WORDS}

    # 중간(70.71)보다 가까운 목록 밖 단어를 두 개 넣는다
    session.add(WordEmbedding(word="밖1", embedding=vec(2, 1), in_list=False))
    session.add(WordEmbedding(word="밖2", embedding=vec(5, 1), in_list=False))
    session.flush()

    after = {w: measure(session, "정답", w).rank for w in WORDS}
    assert after == before
