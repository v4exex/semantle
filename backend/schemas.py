from pydantic import BaseModel


class GameCreated(BaseModel):
    game_id: int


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


class GiveUpResult(BaseModel):
    answer: str
