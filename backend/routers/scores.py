from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import daily
from config import settings
from deps import get_db
from models import Game, Guess, Hint, Score
from schemas import Ranking, RankingItem, ScoreCreated, ScoreRequest
from scoring import compute_score

router = APIRouter(prefix="/api")


def _order(date_: date):
    """랭킹 정렬: 점수 높은 순, 같으면 추측이 적은 쪽, 힌트가 적은 쪽, 먼저 등록한 쪽."""
    return (
        select(Score)
        .where(Score.daily_date == date_)
        .order_by(Score.score.desc(), Score.guess_count, Score.hint_count, Score.id)
    )


@router.post("/scores", response_model=ScoreCreated)
def create_score(body: ScoreRequest, db: Session = Depends(get_db)):
    """오늘의 문제를 맞힌 게임을 랭킹에 올린다. 점수는 서버가 저장해 둔 추측·힌트 기록으로 계산한다."""
    nickname = body.nickname.strip()
    if not 1 <= len(nickname) <= settings.NICKNAME_MAX_LENGTH:
        raise HTTPException(
            status_code=400, detail=f"닉네임은 1~{settings.NICKNAME_MAX_LENGTH}자로 정해 주세요"
        )

    game = db.get(Game, body.game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="없는 게임이에요")
    if game.daily_date is None:
        raise HTTPException(status_code=400, detail="연습 게임은 랭킹에 올릴 수 없어요")

    solved = db.scalar(select(Guess.id).where(Guess.game_id == game.id, Guess.word == game.answer))
    if solved is None:
        raise HTTPException(status_code=400, detail="정답을 맞힌 게임만 랭킹에 올릴 수 있어요")

    if db.scalar(select(Score.id).where(Score.game_id == game.id)) is not None:
        raise HTTPException(status_code=409, detail="이미 랭킹에 올린 게임이에요")
    if db.scalar(
        select(Score.id).where(Score.daily_date == game.daily_date, Score.nickname == nickname)
    ):
        raise HTTPException(status_code=409, detail="오늘 같은 닉네임으로 이미 올렸어요. 다른 닉네임을 써 주세요")

    guess_count = db.scalar(select(func.count()).select_from(Guess).where(Guess.game_id == game.id))
    hint_count = db.scalar(select(func.count()).select_from(Hint).where(Hint.game_id == game.id))
    score = compute_score(guess_count, hint_count)

    db.add(
        Score(
            game_id=game.id,
            daily_date=game.daily_date,
            nickname=nickname,
            score=score,
            guess_count=guess_count,
            hint_count=hint_count,
        )
    )
    try:
        db.commit()
    except IntegrityError:  # 동시에 같은 게임이나 닉네임이 들어온 경우
        db.rollback()
        raise HTTPException(status_code=409, detail="이미 랭킹에 올린 게임이거나 같은 닉네임이 있어요")

    better = db.scalar(
        select(func.count())
        .select_from(Score)
        .where(
            Score.daily_date == game.daily_date,
            (Score.score > score)
            | ((Score.score == score) & (Score.guess_count < guess_count))
            | (
                (Score.score == score)
                & (Score.guess_count == guess_count)
                & (Score.hint_count < hint_count)
            ),
        )
    )
    return ScoreCreated(
        nickname=nickname,
        score=score,
        guess_count=guess_count,
        hint_count=hint_count,
        rank=better + 1,
    )


@router.get("/scores", response_model=Ranking)
def ranking(date: date | None = None, db: Session = Depends(get_db)):
    """그날(기본은 오늘, 한국 시간)의 랭킹 상위 목록. 점수·추측·힌트가 모두 같으면 같은 순위다."""
    day = date or daily.today_kst()
    rows = db.scalars(_order(day).limit(settings.RANKING_LIMIT)).all()

    items = []
    previous_key, rank = None, 0
    for i, row in enumerate(rows, start=1):
        key = (row.score, row.guess_count, row.hint_count)
        if key != previous_key:
            rank = i
        previous_key = key
        items.append(
            RankingItem(
                rank=rank,
                nickname=row.nickname,
                score=row.score,
                guess_count=row.guess_count,
                hint_count=row.hint_count,
            )
        )
    return Ranking(date=day, items=items)
