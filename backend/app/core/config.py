from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "sqlite:///./orbit.db"
    secret_key: str
    anthropic_api_key: str | None = None
    llm_model: str = "claude-opus-5-5"
    dispatch_kill_switch: bool = False
    daily_send_limit_per_user: int = 25
    cors_origins: str = "http://localhost:5173"

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if not v or v.strip() == "change-me" or len(v) < 32:
            raise ValueError("SECRET_KEY must be set to a secure string of at least 32 characters")
        return v


settings = Settings()