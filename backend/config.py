from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DB_URL: str
    VOYAGE_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    FRONTEND_ORIGIN: str = "http://localhost:5173"


settings = Settings()
