"""오늘의 문제: 날짜(한국 시간)마다 정답을 하나 정해 두고 모두가 같은 정답으로 시작한다."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models import DailyAnswer, WordEmbedding

# 한국은 서머타임이 없어서 +9시간 고정이다
KST = timezone(timedelta(hours=9))


def today_kst(now: datetime | None = None) -> date:
    """지금(또는 now)의 한국 시간 날짜. now에는 시간대가 있는 시각을 준다."""
    return (now or datetime.now(timezone.utc)).astimezone(KST).date()


def pick_random_word(session: Session, exclude_used: bool = False) -> str | None:
    """목록 단어 중 무작위로 하나. exclude_used면 이미 오늘의 문제로 쓴 단어는 피한다(다 썼으면 전체에서)."""
    query = select(WordEmbedding.word).where(WordEmbedding.in_list)
    if exclude_used:
        unused = query.where(WordEmbedding.word.not_in(select(DailyAnswer.answer)))
        word = session.scalar(unused.order_by(func.random()).limit(1))
        if word is not None:
            return word
    return session.scalar(query.order_by(func.random()).limit(1))


def get_or_create_daily_answer(session: Session, day: date) -> str | None:
    """day의 정답을 돌려준다. 아직 없으면 무작위로 정해 저장한다. 단어가 하나도 없으면 None."""
    answer = session.scalar(select(DailyAnswer.answer).where(DailyAnswer.day == day))
    if answer is not None:
        return answer

    candidate = pick_random_word(session, exclude_used=True)
    if candidate is None:
        return None

    # 동시에 두 요청이 처음 들어와도 먼저 저장된 정답 하나만 남는다
    session.execute(
        insert(DailyAnswer)
        .values(day=day, answer=candidate)
        .on_conflict_do_nothing(index_elements=[DailyAnswer.day])
    )
    return session.scalar(select(DailyAnswer.answer).where(DailyAnswer.day == day))
