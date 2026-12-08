from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from deps import get_db, get_open_game
from models import Game, WordEmbedding
from schemas import GameCreated, GiveUpRequest, GiveUpResult

router = APIRouter(prefix="/api")


@router.post("/games", response_model=GameCreated)
def create_game(db: Session = Depends(get_db)):
    """새 게임. 목록 단어 중 하나를 정답으로 고른다. 응답에 정답은 없다."""
    answer = db.scalar(
        select(WordEmbedding.word).where(WordEmbedding.in_list).order_by(func.random()).limit(1)
    )
    if answer is None:
        raise HTTPException(status_code=503, detail="단어가 없다. seed.py를 먼저 실행해야 한다")

    game = Game(answer=answer)
    db.add(game)
    db.commit()
    return GameCreated(game_id=game.id)


@router.post("/giveup", response_model=GiveUpResult)
def give_up(body: GiveUpRequest, db: Session = Depends(get_db)):
    game = get_open_game(db, body.game_id)
    game.finished_at = datetime.now()
    db.commit()
    return GiveUpResult(answer=game.answer)
