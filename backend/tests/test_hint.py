import pytest

from config import settings
from hints import find_leak, neighbors_near_rank, text_of
from models import Hint


@pytest.fixture(autouse=True)
def small_settings(monkeypatch):
    # 단어가 4개뿐이라 순위 구간을 작게 바꾼다. 힌트 N번 -> 4위, 3위, 2위, 1위 단어
    monkeypatch.setattr(settings, "HINT_RANKS", [4, 3, 2, 1])
    monkeypatch.setattr(settings, "HINT_SPREAD", 0)
    monkeypatch.setattr(settings, "HINT_RETRIES", 2)


def ask(client, game, n):
    return client.post("/api/hint", json={"game_id": game.id, "n": n})


def give_hints(session, game, count):
    """1번부터 count번까지 이미 받은 상태로 만든다."""
    for n in range(1, count + 1):
        session.add(Hint(game_id=game.id, n=n, text=f"이전 힌트 {n}"))
    session.flush()


# ---- 이웃 단어 뽑기 (정답 기준 순위: 가깝 1, 중간 2, 멀다 3, 반대 4) ----

@pytest.mark.parametrize(
    "rank, spread, expected",
    [
        (1, 0, ["가깝"]),
        (3, 0, ["멀다"]),
        (2, 1, ["가깝", "중간", "멀다"]),
        (1, 1, ["가깝", "중간"]),  # 1위 앞은 없다. 정답(0위)은 포함하지 않는다
        (4, 2, ["중간", "멀다", "반대"]),
    ],
)
def test_neighbors_near_rank(session, words, rank, spread, expected):
    assert neighbors_near_rank(session, "정답", rank, spread) == expected


# ---- 새어 나감 검사 ----

def test_find_leak():
    assert find_leak("이건 정답이다", "정답", ["가깝"]) == "정답"
    assert find_leak("산책을 간다", "정답", ["산"]) is None  # 한 글자 이웃은 검사하지 않는다
    assert find_leak("중간 정도다", "정답", ["중간", "멀다"]) == "중간"
    assert find_leak("바다거북 이야기다", "바다", ["파도"]) == "바다"  # 정답이 포함된 합성어
    assert find_leak("깨끗한 힌트", "정답", ["가깝", "중간"]) is None


# ---- API ----

def test_hint_returns_only_text(client, game, claude):
    r = ask(client, game, 1)

    assert r.status_code == 200
    assert r.json() == {"n": 1, "hint": "좋은 힌트다"}


@pytest.mark.parametrize("n, neighbor", [(1, "반대"), (2, "멀다"), (3, "중간"), (4, "가깝")])
def test_hint_uses_neighbors_of_the_right_rank(client, session, game, claude, n, neighbor):
    give_hints(session, game, n - 1)

    ask(client, game, n)

    call = claude.calls[0]
    assert call["answer"] == "정답"
    assert call["neighbors"] == [neighbor]
    assert (call["n"], call["total"]) == (n, 4)


def test_hint_response_does_not_contain_answer_or_neighbors(client, session, game, claude):
    give_hints(session, game, 1)
    claude.replies = ["물건을 담는 데 쓰는 것이다"]

    text = ask(client, game, 2).json()["hint"]

    assert "정답" not in text and "멀다" not in text


def test_leaked_hint_is_discarded_and_requested_again(client, session, game, claude):
    give_hints(session, game, 1)
    claude.replies = ["이건 정답이다", "멀다고 한다", "깨끗한 힌트"]

    r = ask(client, game, 2)

    assert r.status_code == 200
    assert r.json()["hint"] == "깨끗한 힌트"
    assert len(claude.calls) == 3


def test_always_leaking_hint_fails_after_retries(client, game, claude):
    claude.replies = ["이건 정답이다"]

    r = ask(client, game, 1)

    assert r.status_code == 502
    assert "정답" not in r.json()["detail"]
    assert len(claude.calls) == 1 + settings.HINT_RETRIES


@pytest.mark.parametrize("n", [0, 5, -1])
def test_hint_count_out_of_range_is_rejected(client, game, claude, n):
    r = ask(client, game, n)

    assert r.status_code == 400
    assert "detail" in r.json()
    assert claude.calls == []


def test_hint_after_game_finished_is_rejected(client, game, claude):
    client.post("/api/giveup", json={"game_id": game.id})

    r = ask(client, game, 1)

    assert r.status_code == 400
    assert claude.calls == []


def test_hint_unknown_game_is_404(client, words, claude):
    r = client.post("/api/hint", json={"game_id": 999999, "n": 1})

    assert r.status_code == 404


def test_claude_failure_returns_detail_and_can_be_retried(client, game, claude):
    claude.replies = [RuntimeError("claude down"), "다시 받은 힌트"]

    failed = ask(client, game, 1)
    ok = ask(client, game, 1)  # 서버는 횟수를 세지 않으므로 같은 n을 다시 요청할 수 있다

    assert failed.status_code == 502
    assert "detail" in failed.json()
    assert ok.json() == {"n": 1, "hint": "다시 받은 힌트"}


# ---- Claude 응답에서 문장 꺼내기 ----

class Block:
    def __init__(self, type, text=None):
        self.type = type
        if text is not None:
            self.text = text  # thinking 블록에는 text 속성이 없다


class Message:
    def __init__(self, *content):
        self.content = list(content)


def test_text_of_skips_thinking_blocks():
    message = Message(Block("thinking"), Block("text", " 좋은 힌트다 "))

    assert text_of(message) == "좋은 힌트다"


def test_text_of_joins_text_blocks_and_handles_no_text():
    assert text_of(Message(Block("text", "하나. "), Block("text", "둘."))) == "하나. 둘."
    assert text_of(Message(Block("thinking"))) == ""


# ---- 서버가 힌트를 저장한다 ----

def test_given_hint_is_saved(client, session, game, claude):
    ask(client, game, 1)

    saved = session.query(Hint).filter_by(game_id=game.id).all()
    assert [(h.n, h.text) for h in saved] == [(1, "좋은 힌트다")]


def test_asking_a_given_hint_again_returns_it_without_calling_claude(client, game, claude):
    first = ask(client, game, 1).json()

    again = ask(client, game, 1).json()

    assert again == first
    assert len(claude.calls) == 1  # 두 번째는 저장된 문장이다


def test_skipping_ahead_is_rejected(client, game, claude):
    r = ask(client, game, 3)

    assert r.status_code == 400
    assert "detail" in r.json()
    assert claude.calls == []


def test_hints_must_be_taken_in_order_and_total_is_capped(client, game, claude):
    for n in range(1, 5):
        assert ask(client, game, n).status_code == 200

    assert ask(client, game, 5).status_code == 400  # 이 테스트는 4개짜리 설정이다


def test_failed_hint_is_not_saved_so_it_does_not_count(client, session, game, claude):
    claude.replies = [RuntimeError("claude down")]
    ask(client, game, 1)

    assert session.query(Hint).filter_by(game_id=game.id).count() == 0
