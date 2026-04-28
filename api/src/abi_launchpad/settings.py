from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    tenant_id: str
    client_id: str
    client_secret: SecretStr
    redirect_uri: str

    fabric_sql_conn: SecretStr

    backend_origin: str
    frontend_origin: str

    session_secret: SecretStr

    # Optional with defaults
    log_rate_per_minute: int = 60
    rollup_cron_hour: int = 23
    rollup_cron_minute: int = 30

    # Dev-only: set both to bypass Entra auth (never set in prod)
    dev_auto_login_email: str | None = None
    dev_auto_login_name: str | None = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
