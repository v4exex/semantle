from datetime import date

from pydantic import BaseModel


class GameStart(BaseModel):
    daily: bool = False  # True면 오늘의 문제, False면 연습(무작위 정답)


class GameCreated(BaseModel):
    game_id: int
    daily_date: date | None = None  # 오늘의 문제면 그 날짜(한국 시간), 연습이면 null


class SimilarResult(BaseModel):
    word: str
    similarity: float  # 코사인 유사도 ×100. 정답은 100
    rank: int  # 정답은 0, 가장 가까운 단어가 1
    in_list: bool  # False면 목록 밖 단어. 화면에 "(목록없음)"을 붙인다
    correct: bool


class HintRequest(BaseModel):
    game_id: int
    n: int  # 몇 번째 힌트인지(1부터)


class HintResult(BaseModel):
    n: int
    hint: str


class GiveUpRequest(BaseModel):
    game_id: int


class NearWord(BaseModel):
    word: str
    similarity: float
    rank: int


class GiveUpResult(BaseModel):
    answer: str
    nearest: list[NearWord]  # 정답과 가까운 목록 단어(가까운 순)


class ScoreRequest(BaseModel):
    game_id: int
    nickname: str


class ScoreCreated(BaseModel):
    nickname: str
    score: int
    guess_count: int
    hint_count: int
    rank: int  # 그날 랭킹에서의 순위(같은 점수는 같은 순위)


class RankingItem(BaseModel):
    rank: int
    nickname: str
    score: int
    guess_count: int
    hint_count: int


class Ranking(BaseModel):
    date: date
    items: list[RankingItem]
