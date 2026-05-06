from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).parent.parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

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

    # Microsoft Graph / SharePoint sync (deferred to v2 — unused in v1)
    sharepoint_site_id: str | None = None
    sharepoint_drive_id: str | None = None
    graph_tenant_id: str | None = None
    graph_client_id: str | None = None
    graph_client_secret: SecretStr | None = None

    # Dev-only: set both to bypass Entra auth (never set in prod)
    dev_auto_login_email: str | None = None
    dev_auto_login_name: str | None = None

    # Feature flags
    enable_fabric_probe: bool = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
