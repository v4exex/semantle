"""AI 힌트: 정답 주변의 이웃 단어를 뽑고, Claude로 힌트 문장을 만든다."""

import anthropic
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from models import WordEmbedding


class HintError(Exception):
    """정답이나 이웃 단어가 새지 않는 힌트를 만들지 못했다."""


def neighbors_near_rank(session: Session, answer: str, rank: int, spread: int) -> list[str]:
    """정답에서 rank위 앞뒤 spread개까지의 목록 단어를 가까운 순으로 돌려준다."""
    answer_vec = session.scalar(select(WordEmbedding.embedding).where(WordEmbedding.word == answer))
    distance = WordEmbedding.embedding.cosine_distance(answer_vec)

    first = max(1, rank - spread)
    last = rank + spread
    return list(
        session.scalars(
            select(WordEmbedding.word)
            .where(WordEmbedding.in_list, WordEmbedding.word != answer)
            .order_by(distance, WordEmbedding.word)
            .offset(first - 1)
            .limit(last - first + 1)
        )
    )


def find_leak(text: str, answer: str, neighbors: list[str]) -> str | None:
    """힌트에 정답이나 이웃 단어가 그대로 들어 있으면 그 단어를 돌려준다.

    한 글자 이웃 단어는 다른 낱말 안에 흔히 들어가서 검사하지 않는다.
    """
    if answer in text:
        return answer
    for word in neighbors:
        if len(word) >= 2 and word in text:
            return word
    return None


_SYSTEM = """당신은 한국어 단어 맞히기 게임(꼬맨틀)의 힌트를 쓴다.
정답 단어와 그 주변의 의미가 비슷한 단어들이 주어진다. 정답이 어떤 분야나 성격의 단어인지 한두 문장으로 알려 준다.

반드시 지킬 것:
- 정답을 말하지 않는다. 정답이 들어간 합성어나 같은 어근의 말도 쓰지 않는다
- 주어진 주변 단어를 그대로 쓰지 않는다
- 정답의 첫 글자나 글자 수를 알려 주지 않는다
- 한두 문장, 한국어로만 쓴다. 말투는 부드러운 해요체(~해요, ~이에요)로 통일한다. 힌트 문장만 출력한다"""


def _level(n: int, total: int) -> str:
    if n <= total / 3:
        return "아주 막연하게. 분야나 분위기 정도만 알려 준다."
    if n <= total * 2 / 3:
        return "조금 구체적으로. 어떤 종류의 것인지, 어떤 성질이 있는지 알려 준다."
    return "꽤 구체적으로. 쓰임새나 떠오르는 장면까지 알려 준다. 그래도 정답을 직접 말하지는 않는다."


def text_of(message) -> str:
    """응답에서 문장(text 블록)만 모아 돌려준다. 생각 과정(thinking) 같은 다른 블록은 건너뛴다."""
    return "".join(block.text for block in message.content if block.type == "text").strip()


def ask_claude(answer: str, neighbors: list[str], n: int, total: int) -> str:
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=settings.HINT_MODEL,
        max_tokens=1024,
        system=_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": (
                    f"정답: {answer}\n"
                    f"주변 단어: {', '.join(neighbors)}\n"
                    f"{n}번째 힌트(전체 {total}번)다. {_level(n, total)}"
                ),
            }
        ],
    )
    return text_of(message)


def make_hint(session: Session, answer: str, n: int) -> str:
    """n(1부터)번째 힌트 문장을 만든다. 새어 나온 문장은 버리고 다시 요청한다."""
    total = len(settings.HINT_RANKS)
    rank = settings.HINT_RANKS[n - 1]
    neighbors = neighbors_near_rank(session, answer, rank, settings.HINT_SPREAD)

    for _ in range(1 + settings.HINT_RETRIES):
        text = ask_claude(answer, neighbors, n, total)
        if text and find_leak(text, answer, neighbors) is None:
            return text
    raise HintError("정답이나 이웃 단어가 들어 있지 않은 힌트를 만들지 못했다")
