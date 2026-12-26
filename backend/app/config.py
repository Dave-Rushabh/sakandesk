"""Settings, read from environment variables or backend/.env.

Node equivalent: dotenv + process.env, with a Zod schema that checks the values.
"""

from functools import lru_cache
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SecretStr prints as '**********', so the key can't leak into a log by accident.
    anthropic_api_key: SecretStr = SecretStr("")
    triage_model: str = "claude-haiku-5-5"
    draft_model: str = "claude-sonnet-5-6"
    daily_budget_usd: float = 0.50

    database_url: str = "sqlite:///./sakandesk.db"
    service_api_key: SecretStr = SecretStr("")
    environment: Literal["development", "production"] = "development"
    seed_demo_data: bool = True

    @property
    def demo_mode(self) -> bool:
        """True when there is no Claude key. @property is a getter: settings.demo_mode."""
        return not self.anthropic_api_key.get_secret_value()

    @model_validator(mode="after")
    def require_service_key_in_production(self) -> Self:
        if self.environment == "production" and not self.service_api_key.get_secret_value():
            raise ValueError("SERVICE_API_KEY must be set when ENVIRONMENT=production")
        return self


@lru_cache  # Build the settings once, then return the same object every time.
def get_settings() -> Settings:
    return Settings()
