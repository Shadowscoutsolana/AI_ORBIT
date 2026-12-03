from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    database_url: str = "sqlite:///./orbit.db"
    secret_key: str = "change-me"
    anthropic_api_key: str | None = None
    llm_model: str = "claude-opus-5-5"
    dispatch_kill_switch: bool = False
    daily_send_limit_per_user: int = 25
    cors_origins: str = "http://localhost:5173"


settings = Settings()
