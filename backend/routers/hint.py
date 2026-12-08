import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import hints
from config import settings
from deps import get_db, get_open_game
from schemas import HintRequest, HintResult

router = APIRouter(prefix="/api")
log = logging.getLogger(__name__)


@router.post("/hint", response_model=HintResult)
def hint(body: HintRequest, db: Session = Depends(get_db)):
    game = get_open_game(db, body.game_id)

    total = len(settings.HINT_RANKS)
    if not 1 <= body.n <= total:
        raise HTTPException(status_code=400, detail=f"힌트는 1~{total}번까지 쓸 수 있어요")

    try:
        text = hints.make_hint(db, game.answer, body.n)
    except Exception:
        # 정답과 이웃 단어가 응답에 섞이지 않도록 원인은 로그에만 남긴다(내용은 남기지 않는다)
        log.exception("힌트 생성 실패")
        raise HTTPException(status_code=502, detail="힌트를 만들지 못했어요. 잠시 뒤 다시 해 봐요")

    return HintResult(n=body.n, hint=text)
