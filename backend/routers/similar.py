import logging
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import embedding
from config import settings
from deps import get_db, get_open_game
from models import Guess, WordEmbedding
from ranking import measure
from schemas import SimilarResult

router = APIRouter(prefix="/api")
log = logging.getLogger(__name__)

_HANGUL = re.compile(r"[가-힣]+")


def _check_word(word: str) -> str:
    word = word.strip()
    if not word:
        raise HTTPException(status_code=400, detail="단어를 입력해야 해요")
    if not _HANGUL.fullmatch(word) or len(word) > settings.WORD_MAX_LENGTH:
        raise HTTPException(
            status_code=400, detail=f"한글 1~{settings.WORD_MAX_LENGTH}자만 입력할 수 있어요"
        )
    return word


@router.get("/similar", response_model=SimilarResult)
def similar(game_id: int, word: str, db: Session = Depends(get_db)):
    game = get_open_game(db, game_id)
    word = _check_word(word)

    already = db.scalar(select(Guess.id).where(Guess.game_id == game.id, Guess.word == word))
    if already is not None:
        raise HTTPException(status_code=400, detail="이미 넣어 본 단어예요")

    if db.get(WordEmbedding, word) is None:
        # 목록 밖 단어: Voyage로 조회해서 in_list=False로 저장한다. 다음부터는 다시 조회하지 않는다
        try:
            vector = embedding.embed_word(word)
        except Exception:
            log.exception("Voyage 조회 실패")
            raise HTTPException(status_code=502, detail="단어를 조회하지 못했어요. 잠시 뒤 다시 해 봐요")
        db.execute(
            insert(WordEmbedding)
            .values(word=word, embedding=vector, in_list=False)
            .on_conflict_do_nothing(index_elements=[WordEmbedding.word])
        )

    measured = measure(db, game.answer, word)
    correct = word == game.answer
    db.add(Guess(game_id=game.id, word=word))
    if correct:
        game.finished_at = datetime.now()
    try:
        db.commit()
    except IntegrityError:  # 같은 단어를 동시에 두 번 보낸 경우
        db.rollback()
        raise HTTPException(status_code=400, detail="이미 넣어 본 단어예요")

    return SimilarResult(
        word=word,
        similarity=measured.similarity,
        rank=measured.rank,
        in_list=measured.in_list,
        correct=correct,
    )
