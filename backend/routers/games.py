from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import daily
from deps import get_db, get_open_game
from models import Game
from config import settings
from ranking import nearest_words
from schemas import GameCreated, GameStart, GiveUpRequest, GiveUpResult

router = APIRouter(prefix="/api")


@router.post("/games", response_model=GameCreated)
def create_game(body: GameStart | None = None, db: Session = Depends(get_db)):
    """새 게임. 응답에 정답은 없다.

    daily=true: 오늘(한국 시간)의 문제. 같은 날에는 모두 같은 정답이다.
    daily=false(기본): 목록 단어 중 무작위 정답으로 하는 연습 게임.
    """
    day = daily.today_kst() if body and body.daily else None
    if day is not None:
        answer = daily.get_or_create_daily_answer(db, day)
    else:
        answer = daily.pick_random_word(db)
    if answer is None:
        raise HTTPException(status_code=503, detail="단어가 없어요. seed.py를 먼저 실행해야 해요")

    game = Game(answer=answer, daily_date=day)
    db.add(game)
    db.commit()
    return GameCreated(game_id=game.id, daily_date=day)


@router.post("/giveup", response_model=GiveUpResult)
def give_up(body: GiveUpRequest, db: Session = Depends(get_db)):
    game = get_open_game(db, body.game_id)
    game.finished_at = datetime.now()
    db.commit()
    return GiveUpResult(
        answer=game.answer,
        nearest=nearest_words(db, game.answer, settings.NEAREST_LIMIT),
    )
