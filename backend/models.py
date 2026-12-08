from datetime import date, datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import ForeignKey, UniqueConstraint, func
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


class Guess(Base):
    """한 게임에서 입력한 단어. 중복 입력을 막고 추측 횟수를 세는 데 쓴다."""

    __tablename__ = "guesses"
    __table_args__ = (UniqueConstraint("game_id", "word"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    word: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Hint(Base):
    """한 게임에서 받은 힌트. 사용한 힌트 횟수를 세고, 같은 힌트를 다시 요청하면 저장된 문장을 돌려준다."""

    __tablename__ = "hints"
    __table_args__ = (UniqueConstraint("game_id", "n"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    n: Mapped[int]  # 몇 번째 힌트인지(1부터)
    text: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Score(Base):
    """오늘의 문제 랭킹. 추측·힌트 횟수는 서버가 저장한 guesses, hints에서 세어 점수를 계산한다."""

    __tablename__ = "scores"
    # 같은 날에는 닉네임 하나로 한 번만 등록할 수 있다
    __table_args__ = (UniqueConstraint("daily_date", "nickname"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # 한 게임당 한 번만 등록
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), unique=True)
    daily_date: Mapped[date]
    nickname: Mapped[str]
    score: Mapped[int]
    guess_count: Mapped[int]
    hint_count: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
