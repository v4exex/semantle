"""data/word_vectors.json을 word_embeddings 테이블에 적재한다. 여러 번 돌려도 중복되지 않는다."""

import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database import SessionLocal
from models import EMBEDDING_DIM, WordEmbedding

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
VECTORS_PATH = DATA_DIR / "word_vectors.json"
WORDS_PATH = DATA_DIR / "words.txt"
CHUNK = 200


def seed(
    session: Session,
    vectors_path: Path = VECTORS_PATH,
    words_path: Path = WORDS_PATH,
) -> int:
    """벡터 파일의 모든 단어를 in_list=True로 넣거나 갱신한다. 넣은 단어 수를 돌려준다.

    commit은 호출하는 쪽이 한다.
    """
    items = json.loads(vectors_path.read_text(encoding="utf-8"))

    rows = []
    for item in items:
        if len(item["embedding"]) != EMBEDDING_DIM:
            raise ValueError(
                f"'{item['word']}'의 벡터가 {EMBEDDING_DIM}차원이 아니다: {len(item['embedding'])}"
            )
        rows.append({"word": item["word"], "embedding": item["embedding"], "in_list": True})

    for i in range(0, len(rows), CHUNK):
        stmt = insert(WordEmbedding).values(rows[i : i + CHUNK])
        stmt = stmt.on_conflict_do_update(
            index_elements=[WordEmbedding.word],
            set_={"embedding": stmt.excluded.embedding, "in_list": True},
        )
        session.execute(stmt)

    if words_path.exists():
        in_vectors = {r["word"] for r in rows}
        in_words = {w.strip() for w in words_path.read_text(encoding="utf-8").splitlines() if w.strip()}
        if in_vectors != in_words:
            print(
                f"주의: words.txt와 word_vectors.json의 단어가 다르다 "
                f"(txt에만 {len(in_words - in_vectors)}개, json에만 {len(in_vectors - in_words)}개)"
            )

    return len(rows)


if __name__ == "__main__":
    with SessionLocal() as session:
        count = seed(session)
        session.commit()
    print(f"{count}개 단어를 word_embeddings에 넣었다")
