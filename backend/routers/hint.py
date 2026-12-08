import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import hints
from config import settings
from deps import get_db, get_open_game
from models import Hint
from schemas import HintRequest, HintResult

router = APIRouter(prefix="/api")
log = logging.getLogger(__name__)


@router.post("/hint", response_model=HintResult)
def hint(body: HintRequest, db: Session = Depends(get_db)):
    game = get_open_game(db, body.game_id)

    total = len(settings.HINT_RANKS)
    if not 1 <= body.n <= total:
        raise HTTPException(status_code=400, detail=f"힌트는 1~{total}번까지 쓸 수 있어요")

    given = {h.n: h.text for h in db.scalars(select(Hint).where(Hint.game_id == game.id))}

    # 이미 받은 힌트는 저장된 문장을 그대로 돌려준다(Claude를 다시 부르지 않고, 횟수도 늘지 않는다)
    if body.n in given:
        return HintResult(n=body.n, hint=given[body.n])

    # 건너뛰고 뒤의 힌트를 먼저 받을 수는 없다. 힌트는 1번부터 순서대로 쓴다
    if body.n != len(given) + 1:
        raise HTTPException(status_code=400, detail="힌트는 1번부터 순서대로 받을 수 있어요")

    try:
        text = hints.make_hint(db, game.answer, body.n)
    except Exception:
        # 정답과 이웃 단어가 응답에 섞이지 않도록 원인은 로그에만 남긴다(내용은 남기지 않는다)
        log.exception("힌트 생성 실패")
        raise HTTPException(status_code=502, detail="힌트를 만들지 못했어요. 잠시 뒤 다시 해 봐요")

    db.add(Hint(game_id=game.id, n=body.n, text=text))
    try:
        db.commit()
    except IntegrityError:  # 같은 힌트를 동시에 두 번 요청한 경우: 먼저 저장된 문장을 돌려준다
        db.rollback()
        text = db.scalar(select(Hint.text).where(Hint.game_id == game.id, Hint.n == body.n))

    return HintResult(n=body.n, hint=text)
