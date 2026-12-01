from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App configuration, loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    database_url: str = 'sqlite:///./handoff.db'
    cors_origins: str = 'http://localhost:5173'
    github_token: str = ''
    anthropic_api_key: str = ''
    anthropic_model: str = 'claude-sonnet-5-5'
    anthropic_timeout_seconds: float = 60.0
    anthropic_max_tokens: int = 4096
    ai_pipeline: str = 'app.ai.stub:StubPipeline'

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(',') if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
