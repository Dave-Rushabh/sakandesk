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
    # Writes the reply when a request is simple. See choose_model in services/drafting.py.
    simple_draft_model: str = "claude-haiku-5-5"
    daily_budget_usd: float = 0.50

    database_url: str = "sqlite:///./sakandesk.db"
    service_api_key: SecretStr = SecretStr("")
    # A second key, for the property company's own website. It can only send requests in.
    intake_api_key: SecretStr = SecretStr("")
    # "demo" is a public website with invented data, for example a portfolio.
    environment: Literal["development", "demo", "production"] = "development"
    seed_demo_data: bool = True

    @property
    def demo_mode(self) -> bool:
        """True when there is no Claude key. @property is a getter: settings.demo_mode."""
        return not self.anthropic_api_key.get_secret_value()

    @property
    def public_demo(self) -> bool:
        return self.environment == "demo"

    @model_validator(mode="after")
    def refuse_unsafe_settings(self) -> Self:
        """The app won't start online with a setting that is only safe on your own computer."""
        if self.environment == "development":
            return self
        if len(self.service_api_key.get_secret_value()) < 32:
            raise ValueError("SERVICE_API_KEY needs at least 32 characters")
        if 0 < len(self.intake_api_key.get_secret_value()) < 32:
            raise ValueError("INTAKE_API_KEY needs at least 32 characters, or leave it empty")
        if self.database_url.startswith("sqlite"):
            raise ValueError("DATABASE_URL is missing: connect a PostgreSQL database")
        if self.environment == "production" and self.seed_demo_data:
            raise ValueError("SEED_DEMO_DATA must be false: demo passwords are public")
        return self


@lru_cache  # Build the settings once, then return the same object every time.
def get_settings() -> Settings:
    return Settings()
