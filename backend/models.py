from datetime import date, datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

EMBEDDING_DIM = 1024


class WordEmbedding(Base):
    __tablename__ = "word_embeddings"

    word: Mapped[str] = mapped_column(primary_key=True)
    embedding: Mapped[list[float]] = mapped_column(VECTOR(EMBEDDING_DIM))
    # True: data/ 단어 목록의 단어. False: 사용자가 입력해 Voyage로 조회한 목록 밖 단어
    in_list: Mapped[bool] = mapped_column(default=False, server_default="false")


class DailyAnswer(Base):
    """날짜(한국 시간)별 오늘의 문제 정답. 그날 처음 요청할 때 정해서 저장하고 모두가 같은 정답을 쓴다."""

    __tablename__ = "daily_answers"

    day: Mapped[date] = mapped_column(primary_key=True)
    answer: Mapped[str] = mapped_column(ForeignKey("word_embeddings.word"))


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    answer: Mapped[str] = mapped_column(ForeignKey("word_embeddings.word"))
    # 오늘의 문제면 그 날짜, 연습 게임이면 비어 있다
    daily_date: Mapped[date | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(default=None)


class Score(Base):
    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    # 한 게임당 한 번만 등록
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), unique=True)
    nickname: Mapped[str]
    score: Mapped[int]
    guess_count: Mapped[int]
    hint_count: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
