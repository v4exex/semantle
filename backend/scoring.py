"""오늘의 문제 점수 계산."""

from config import settings


def compute_score(guess_count: int, hint_count: int) -> int:
    """추측과 힌트가 적을수록 높다. 0점 아래로는 내려가지 않는다."""
    score = (
        settings.SCORE_BASE
        - guess_count * settings.SCORE_PER_GUESS
        - hint_count * settings.SCORE_PER_HINT
    )
    return max(0, score)
