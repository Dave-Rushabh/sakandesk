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
    # A second key, for the property company's own website. It can only send requests in.
    intake_api_key: SecretStr = SecretStr("")
    environment: Literal["development", "production"] = "development"
    seed_demo_data: bool = True

    @property
    def demo_mode(self) -> bool:
        """True when there is no Claude key. @property is a getter: settings.demo_mode."""
        return not self.anthropic_api_key.get_secret_value()

    @model_validator(mode="after")
    def refuse_unsafe_production(self) -> Self:
        """The app won't start in production with a setting that is only safe for a demo."""
        if self.environment == "production":
            if len(self.service_api_key.get_secret_value()) < 32:
                raise ValueError("SERVICE_API_KEY needs at least 32 characters in production")
            if self.seed_demo_data:
                raise ValueError("SEED_DEMO_DATA must be false: demo passwords are public")
        return self


@lru_cache  # Build the settings once, then return the same object every time.
def get_settings() -> Settings:
    return Settings()
