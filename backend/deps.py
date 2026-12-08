from collections.abc import Iterator

from fastapi import HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Game


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def get_open_game(db: Session, game_id: int) -> Game:
    """진행 중인 게임을 돌려준다. 없으면 404, 이미 끝났으면 400."""
    game = db.get(Game, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="없는 게임이에요")
    if game.finished_at is not None:
        raise HTTPException(status_code=400, detail="이미 끝난 게임이에요")
    return game
