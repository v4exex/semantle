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
정답 단어와 그 주변의 의미가 비슷한 단어들이 주어진다.

이 게임에서 힌트는 정답을 알려 주는 것이 아니라, 플레이어가 스스로 정답에 다가가도록 살짝 밀어 주는 것이다.
힌트가 너무 쉬우면 게임이 망가진다. 이전에 당신이 정답의 뜻을 그대로 풀어 써서, 플레이어가 힌트 한 줄만 읽고 정답을 바로 맞힌 적이 있다. 그것은 명백한 실패였고 다시는 일어나서는 안 된다. 정신 차리고 아래 규칙을 하나도 빠짐없이, 엄격하게 지켜라.

절대 어기면 안 되는 규칙:
- 정답의 뜻을 설명하거나, 사전 정의처럼 풀어 쓰거나, 정답을 다른 말로 바꿔 말하지 않는다. 그것이 가장 큰 위반이다
- 정답과 가장 먼저 떠오르는 짝(대표적인 쓰임, 대표적인 장소나 상황)을 말하지 않는다
- 정답을 말하지 않는다. 정답이 들어간 합성어나 같은 어근의 말도 쓰지 않는다
- 주어진 주변 단어를 그대로 쓰지 않는다
- 정답의 첫 글자나 글자 수를 알려 주지 않는다
- 한두 문장, 한국어로만 쓴다. 말투는 부드러운 해요체(~해요, ~이에요)로 통일한다. 힌트 문장만 출력한다

내보내기 전에 반드시 스스로 검사한다: 지금 쓴 문장만 읽고 정답을 한 번에 떠올릴 수 있는가? 그렇다면 너무 쉬운 것이니 버리고, 더 막연하게 다시 쓴다.

예시 (정답이 '우산'일 때):
- 나쁜 힌트: "비가 올 때 머리 위로 펼쳐서 쓰는 물건이에요." (뜻을 풀어 쓴 것. 바로 맞힌다. 금지)
- 좋은 힌트: "일상에서 자주 마주치지만 날씨에 따라 존재감이 달라지는 것이에요." (막연해서 후보가 많이 남는다)"""


def _level(n: int, total: int) -> str:
    if n <= total / 3:
        return (
            "매우 엄격하게 막연히 쓴다. 정답의 뜻을 설명하거나 풀어 쓰는 것은 금지다. "
            "정답이 속한 아주 넓은 범주나 막연한 느낌만 말한다. "
            "이 문장만 읽고 정답 후보가 수십 개는 남아야 한다. 정답이 쉽게 떠오르면 실패다."
        )
    if n <= total * 2 / 3:
        return (
            "조금만 구체적으로 쓴다. 어떤 종류의 것인지, 어떤 성질이 있는지까지만 말한다. "
            "뜻을 정의하듯 풀어 쓰는 것은 여전히 금지다. 후보가 여러 개 남아야 한다."
        )
    return "꽤 구체적으로 쓴다. 쓰임새나 떠오르는 장면까지 알려 줄 수 있다. 그래도 정답을 직접 말하거나 뜻을 그대로 풀이하지는 않는다."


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
