"""정답과의 유사도와 순위를 계산한다. 모두 SQL(pgvector의 코사인 거리)로 한다.

- 유사도: 코사인 유사도 ×100 (정답 100)
- 순위: 정답이 0위. 그 외에는 "정답을 뺀 목록 단어(in_list) 중 나보다 정답에 가까운 단어 수 + 1"
  목록 밖 단어는 목록에 끼워 넣었을 때의 자리이고, 목록 단어의 순위를 밀어내지 않는다.
"""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import WordEmbedding


@dataclass
class Measured:
    similarity: float
    rank: int
    in_list: bool


def measure(session: Session, answer: str, word: str) -> Measured | None:
    """word의 유사도와 순위를 돌려준다. word가 word_embeddings에 없으면 None."""
    guess = session.get(WordEmbedding, word)
    if guess is None:
        return None

    if word == answer:
        return Measured(similarity=100.0, rank=0, in_list=guess.in_list)

    answer_vec = session.scalar(
        select(WordEmbedding.embedding).where(WordEmbedding.word == answer)
    )
    if answer_vec is None:
        raise ValueError(f"정답 '{answer}'의 벡터가 없다")

    distance = WordEmbedding.embedding.cosine_distance(answer_vec)

    guess_distance = session.scalar(
        select(distance).where(WordEmbedding.word == word)
    )

    closer = session.scalar(
        select(func.count())
        .select_from(WordEmbedding)
        .where(
            WordEmbedding.in_list,
            WordEmbedding.word != answer,
            WordEmbedding.word != word,
            distance < guess_distance,
        )
    )

    return Measured(
        similarity=round(100 * (1 - guess_distance), 2),
        rank=closer + 1,
        in_list=guess.in_list,
    )


def nearest_words(session: Session, answer: str, limit: int) -> list[dict]:
    """정답과 가까운 목록 단어를 가까운 순으로 돌려준다(정답 제외, 순위는 1부터)."""
    answer_vec = session.scalar(select(WordEmbedding.embedding).where(WordEmbedding.word == answer))
    distance = WordEmbedding.embedding.cosine_distance(answer_vec)

    rows = session.execute(
        select(WordEmbedding.word, distance)
        .where(WordEmbedding.in_list, WordEmbedding.word != answer)
        .order_by(distance, WordEmbedding.word)
        .limit(limit)
    ).all()
    return [
        {"word": word, "similarity": round(100 * (1 - d), 2), "rank": i}
        for i, (word, d) in enumerate(rows, start=1)
    ]
