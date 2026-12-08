import json

import pytest
from sqlalchemy import func, select

from models import EMBEDDING_DIM, WordEmbedding
from seed import seed


def vec(first: float) -> list[float]:
    return [first] + [0.0] * (EMBEDDING_DIM - 1)


@pytest.fixture
def vectors_file(tmp_path):
    path = tmp_path / "word_vectors.json"
    data = [{"word": "바다", "embedding": vec(1.0)}, {"word": "산", "embedding": vec(0.5)}]
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def count(session) -> int:
    return session.scalar(select(func.count()).select_from(WordEmbedding))


def test_seed_inserts_words_as_in_list(session, vectors_file, tmp_path):
    n = seed(session, vectors_file, tmp_path / "none.txt")

    assert n == 2
    assert count(session) == 2
    rows = session.scalars(select(WordEmbedding)).all()
    assert all(r.in_list for r in rows)


def test_seed_twice_does_not_duplicate(session, vectors_file, tmp_path):
    seed(session, vectors_file, tmp_path / "none.txt")
    seed(session, vectors_file, tmp_path / "none.txt")

    assert count(session) == 2


def test_seed_marks_existing_non_list_word_as_in_list(session, vectors_file, tmp_path):
    session.add(WordEmbedding(word="바다", embedding=vec(0.1), in_list=False))
    session.flush()

    seed(session, vectors_file, tmp_path / "none.txt")

    row = session.get(WordEmbedding, "바다")
    assert row.in_list is True
    assert row.embedding[0] == pytest.approx(1.0)


def test_seed_rejects_wrong_dimension(session, tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps([{"word": "바다", "embedding": [1.0, 2.0]}]), encoding="utf-8")

    with pytest.raises(ValueError):
        seed(session, path, tmp_path / "none.txt")


def test_seed_warns_when_words_txt_differs(session, vectors_file, tmp_path, capsys):
    words = tmp_path / "words.txt"
    words.write_text("바다\n강\n", encoding="utf-8")

    seed(session, vectors_file, words)

    assert "주의" in capsys.readouterr().out
