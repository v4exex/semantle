from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DB_URL: str
    VOYAGE_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    FRONTEND_ORIGIN: str = "http://localhost:5173"

    VOYAGE_MODEL: str = "voyage-4-lite"
    HINT_MODEL: str = "claude-haiku-5-5"

    # 입력 제한: 한글 완성형 1~WORD_MAX_LENGTH자
    WORD_MAX_LENGTH: int = 10

    # N번째 힌트가 쓰는 순위. 리스트 길이가 곧 한 게임에서 쓸 수 있는 힌트 횟수다
    HINT_RANKS: list[int] = [300, 150, 80, 40, 15, 5]
    # 해당 순위의 앞뒤로 몇 개씩 묶을지
    HINT_SPREAD: int = 3
    # 정답이나 이웃 단어가 새어 나온 힌트를 버리고 다시 요청하는 최대 횟수
    HINT_RETRIES: int = 2

    # 점수 = SCORE_BASE - 추측 횟수 * SCORE_PER_GUESS - 힌트 횟수 * SCORE_PER_HINT (0점 미만은 0점)
    SCORE_BASE: int = 1000
    SCORE_PER_GUESS: int = 10
    SCORE_PER_HINT: int = 50
    NICKNAME_MAX_LENGTH: int = 10
    RANKING_LIMIT: int = 10
    # 포기했을 때 보여 주는 가까운 단어 수
    NEAREST_LIMIT: int = 10


settings = Settings()
