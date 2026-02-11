from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="RAGKART_", extra="ignore")

    env: str = "dev"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = "sqlite:///./ragkart.sqlite3"
    redis_url: str = "redis://localhost:6379/0"
    queue_mode: str = "inline"
    default_currency: str = "USD"

    viewer_token: str = "viewer-token"
    operator_token: str = "operator-token"
    admin_token: str = "admin-token"

    citation_required_default: bool = True
    reports_dir: str = "artifacts/reports"

    accuracy_weight_grounded: float = 0.7
    accuracy_weight_faithfulness: float = 0.3
    hallucination_penalty: float = 0.25
    uncited_penalty: float = 0.10
    budget_default_cap_usd: float = 0.02
    speed_default_cap_ms: int = 3000
    cup_completion_threshold: float = 0.95

    @property
    def reports_path(self) -> Path:
        return Path(self.reports_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()