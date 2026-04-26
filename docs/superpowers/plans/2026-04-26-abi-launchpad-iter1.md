# ABI Launchpad — Iteration 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a working internal hub centred on a searchable Power BI / Fabric report catalog, with per-workspace domain pages, Entra-authenticated user logging, and a weekly rollup job. Iteration 1 = end-to-end usable on the intranet for a small pilot of approved workspaces.

**Architecture:** React + Vite SPA → FastAPI BFF backend (Entra ID SSO, on-behalf-of to Fabric REST) → Fabric SQL/Lakehouse (catalog, curated metadata, logging). Static SPA hosted on IIS/SharePoint; backend on internal VM or App Service; nightly Fabric sync notebook populates `catalog_sync`.

**Tech Stack:**

- **Frontend:** React 18, TypeScript, Vite, React Router v6, Tailwind CSS, MSAL.js *(only for the redirect handshake — tokens stay server-side)*.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `msal` (Microsoft auth library), `httpx`, APScheduler, `slowapi` (rate limit), `python-jose` *(if needed)*. Plain `pip` + `venv` for dependency management (project venv at `api/.venv/`).
- **Database:** Fabric SQL endpoint (SQL Server dialect) in prod via `pyodbc`; SQLite in-memory for tests.
- **Testing:** `pytest`, `pytest-asyncio`, `httpx.AsyncClient` for API tests, Vitest + React Testing Library for the SPA.
- **CI:** GitHub Actions or Azure DevOps (specifics out of scope here — task only adds the workflow file).

**Spec source:** [`docs/wiki/`](../../wiki/README.md) — read this before each task. Update wiki pages whenever a task changes a documented behaviour.

---

## Prerequisites (manual, do before Phase 0)

These cannot be automated. Capture the values in a `.env` file (never committed). Task 1 creates `.env.example` with placeholders.

- [ ] **Entra app registration**
  - Register a single-tenant app in Entra ID called `ABI Launchpad`.
  - Redirect URI: `https://<your-host>/api/auth/callback`.
  - API permissions (delegated): `User.Read`, plus the Fabric API scopes you need (e.g. `https://api.fabric.microsoft.com/.default`).
  - Create a client secret; copy `TENANT_ID`, `CLIENT_ID`, `CLIENT_SECRET`.
- [ ] **Fabric SQL endpoint connection**
  - Identify the SQL endpoint connection string for the workspace that hosts the Launchpad tables.
  - Capture `FABRIC_SQL_CONN` (ODBC connection string).
- [ ] **Pick the host for the backend**
  - Internal VM with reverse proxy (nginx/IIS), Azure App Service, or container — any one is fine. Capture the public origin as `BACKEND_ORIGIN` for CSP/CORS config.
- [ ] **Pick the host for the static frontend**
  - Decide: IIS folder, SharePoint document library, or Azure Storage static site. Capture as `FRONTEND_ORIGIN`.

---

## Phase 0 — Repo scaffolding

### Task 1: Initialise repo

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `.env.example`
- Create: `.editorconfig`

- [ ] **Step 1: `git init` and add a baseline `.gitignore`**

```bash
cd /Users/David/Documents/Repo/bi_launchpad
git init
```

Write `.gitignore`:

```gitignore
# Python
__pycache__/
*.pyc
.venv/
.pytest_cache/
.coverage
htmlcov/

# Node
node_modules/
dist/
.vite/
*.tsbuildinfo

# Editor
.idea/
.vscode/
.DS_Store

# Env
.env
.env.local

# Superpowers session artifacts
.superpowers/
```

- [ ] **Step 2: Write `README.md`**

```markdown
# ABI Launchpad

Internal hub for the ABI report catalog. Static React SPA + FastAPI backend, talking to Fabric.

- Spec & living docs: [`docs/wiki/`](docs/wiki/README.md)
- Implementation plan: [`docs/superpowers/plans/`](docs/superpowers/plans/)
- Frontend: [`web/`](web/)
- Backend: [`api/`](api/)
- Fabric pipelines: [`fabric/`](fabric/)

See `docs/wiki/architecture.md` for the high-level shape.
```

- [ ] **Step 3: Write `.env.example`**

```bash
# Entra ID (BFF auth)
TENANT_ID=
CLIENT_ID=
CLIENT_SECRET=
REDIRECT_URI=http://localhost:8000/api/auth/callback

# Fabric SQL endpoint
FABRIC_SQL_CONN=

# Origins
BACKEND_ORIGIN=http://localhost:8000
FRONTEND_ORIGIN=http://localhost:5173

# Session
SESSION_SECRET=change-me-to-a-long-random-string
```

- [ ] **Step 4: Write `.editorconfig`**

```ini
root = true

[*]
indent_style = space
indent_size = 2
end_of_line = lf
charset = utf-8
trim_trailing_whitespace = true
insert_final_newline = true

[*.py]
indent_size = 4
```

- [ ] **Step 5: Commit**

```bash
git add .gitignore README.md .env.example .editorconfig
git commit -m "chore: initial repo scaffolding"
```

---

### Task 2: Top-level directory layout

**Files:**
- Create: `api/.gitkeep`
- Create: `web/.gitkeep`
- Create: `fabric/.gitkeep`

- [ ] **Step 1: Create empty subdirs as placeholders**

```bash
mkdir -p api web fabric
touch api/.gitkeep web/.gitkeep fabric/.gitkeep
```

- [ ] **Step 2: Commit**

```bash
git add api/.gitkeep web/.gitkeep fabric/.gitkeep
git commit -m "chore: add api/web/fabric directory placeholders"
```

---

## Phase 1 — Backend foundation

### Task 3: Backend Python project skeleton

**Files:**
- Create: `api/pyproject.toml`
- Create: `api/src/abi_launchpad/__init__.py`
- Create: `api/src/abi_launchpad/main.py`
- Create: `api/tests/__init__.py`
- Create: `api/tests/test_health.py`
- Create: `api/.python-version`

- [ ] **Step 1: Write `api/pyproject.toml`**

```toml
[project]
name = "abi-launchpad-api"
version = "0.1.0"
description = "ABI Launchpad backend"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.30",
  "pydantic>=2.7",
  "pydantic-settings>=2.3",
  "sqlalchemy>=2.0",
  "alembic>=1.13",
  "pyodbc>=5.1",
  "msal>=1.30",
  "httpx>=0.27",
  "itsdangerous>=2.2",
  "apscheduler>=3.10",
  "slowapi>=0.1.9",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2",
  "pytest-asyncio>=0.23",
  "pytest-cov>=5.0",
  "ruff>=0.5",
  "aiosqlite>=0.20",
]

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"
```

- [ ] **Step 2: Write `api/.python-version`**

```
3.12
```

- [ ] **Step 3: Create the FastAPI app stub at `api/src/abi_launchpad/main.py`**

```python
from fastapi import FastAPI

app = FastAPI(title="ABI Launchpad API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Empty `api/src/abi_launchpad/__init__.py` and `api/tests/__init__.py`.

- [ ] **Step 4: Write the failing health-check test at `api/tests/test_health.py`**

```python
from fastapi.testclient import TestClient

from abi_launchpad.main import app


def test_health_returns_ok():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 5: Install deps and run tests**

```bash
cd api
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v
```

Expected: 1 passed.

Notes:
- The venv lives at `api/.venv/` and is git-ignored (see root `.gitignore`).
- `pyodbc` may fail to install on macOS without the Microsoft ODBC driver installed. If so, temporarily comment it out in `pyproject.toml` for local dev — production hosts will have it. The plan-level CI job is responsible for the prod-facing install.

- [ ] **Step 6: Commit**

```bash
git add api/pyproject.toml api/.python-version api/src api/tests
git commit -m "feat(api): scaffold FastAPI app with health endpoint"
```

---

### Task 4: Settings loader with `pydantic-settings`

**Files:**
- Create: `api/src/abi_launchpad/settings.py`
- Create: `api/tests/test_settings.py`

- [ ] **Step 1: Write the failing test at `api/tests/test_settings.py`**

```python
import os

from abi_launchpad.settings import Settings


def test_settings_load_from_env(monkeypatch):
    monkeypatch.setenv("TENANT_ID", "t-123")
    monkeypatch.setenv("CLIENT_ID", "c-123")
    monkeypatch.setenv("CLIENT_SECRET", "secret")
    monkeypatch.setenv("REDIRECT_URI", "http://localhost:8000/api/auth/callback")
    monkeypatch.setenv("FABRIC_SQL_CONN", "Driver=ODBC;Server=...")
    monkeypatch.setenv("BACKEND_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)

    s = Settings()

    assert s.tenant_id == "t-123"
    assert s.frontend_origin == "http://localhost:5173"
    assert s.session_secret.get_secret_value() == "x" * 32
```

- [ ] **Step 2: Run the test to confirm it fails**

```bash
cd api
.venv/bin/pytest tests/test_settings.py -v
```

Expected: ImportError or test failure.

- [ ] **Step 3: Implement `api/src/abi_launchpad/settings.py`**

```python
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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Run the test to confirm it passes**

```bash
.venv/bin/pytest tests/test_settings.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add api/src/abi_launchpad/settings.py api/tests/test_settings.py
git commit -m "feat(api): add typed settings loader"
```

---

### Task 5: Database connection + Alembic setup

**Files:**
- Create: `api/src/abi_launchpad/db.py`
- Create: `api/alembic.ini`
- Create: `api/migrations/env.py`
- Create: `api/migrations/script.py.mako`
- Create: `api/migrations/versions/.gitkeep`
- Create: `api/tests/conftest.py`
- Create: `api/tests/test_db.py`

- [ ] **Step 1: Write the failing connection test at `api/tests/test_db.py`**

```python
import pytest
from sqlalchemy import text

from abi_launchpad.db import get_engine


@pytest.mark.asyncio
async def test_engine_connects_and_runs_select_1(sqlite_url):
    engine = get_engine(sqlite_url)
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
```

And the shared fixture in `api/tests/conftest.py`:

```python
import pytest


@pytest.fixture
def sqlite_url() -> str:
    """In-memory SQLite for fast unit tests."""
    return "sqlite+aiosqlite:///:memory:"
```

- [ ] **Step 2: Run the test to confirm it fails**

```bash
cd api
.venv/bin/pytest tests/test_db.py -v
```

Expected: ImportError on `abi_launchpad.db`.

- [ ] **Step 3: Implement `api/src/abi_launchpad/db.py`**

```python
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


def get_engine(url: str) -> AsyncEngine:
    """Build an AsyncEngine. Use SQLite for tests, pyodbc for prod."""
    return create_async_engine(url, future=True)


def get_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def session_dependency(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as session:
        yield session
```

- [ ] **Step 4: Run test, confirm it passes**

```bash
.venv/bin/pytest tests/test_db.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Initialise Alembic**

```bash
cd api
.venv/bin/alembic init -t async migrations
```

Edit `api/alembic.ini` — set `script_location = migrations` and leave `sqlalchemy.url` empty (env reads from settings).

- [ ] **Step 6: Wire `migrations/env.py` to project metadata**

Replace the body of `migrations/env.py` with:

```python
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from abi_launchpad.db import Base
from abi_launchpad.settings import get_settings

# Import all models so Alembic sees them in metadata (added in later tasks).
# from abi_launchpad import models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.fabric_sql_conn.get_secret_value())

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 7: Commit**

```bash
git add api/src/abi_launchpad/db.py api/alembic.ini api/migrations/ api/tests/conftest.py api/tests/test_db.py
git commit -m "feat(api): db engine + alembic scaffolding"
```

---

### Task 6: ORM models for catalog + curated metadata

**Files:**
- Create: `api/src/abi_launchpad/models.py`
- Create: `api/tests/test_models.py`
- Create: `api/migrations/versions/0001_initial.py` *(generated)*

- [ ] **Step 1: Write the failing model-shape test at `api/tests/test_models.py`**

```python
from sqlalchemy.ext.asyncio import create_async_engine

from abi_launchpad.db import Base
from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


async def test_models_create_against_sqlite(sqlite_url):
    engine = create_async_engine(sqlite_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    expected_tables = {
        "catalog_sync",
        "domain_metadata",
        "report_metadata",
        "lineage_sources",
        "report_lineage",
        "report_videos",
    }

    async with engine.connect() as conn:
        names = {row[0] for row in (await conn.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )).fetchall()}
    assert expected_tables.issubset(names)
```

- [ ] **Step 2: Run the test to confirm it fails**

```bash
cd api
.venv/bin/pytest tests/test_models.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `api/src/abi_launchpad/models.py`**

Refer to [`docs/wiki/data-model.md`](../../wiki/data-model.md) for column-level rationale.

```python
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from abi_launchpad.db import Base


class CatalogSync(Base):
    """Synced from Fabric every night. Treat as read-only from the API."""

    __tablename__ = "catalog_sync"

    report_id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(index=True)
    workspace_name: Mapped[str] = mapped_column(String(255))
    app_url: Mapped[str] = mapped_column(String(1024))
    report_name: Mapped[str] = mapped_column(String(255))
    report_url: Mapped[str] = mapped_column(String(1024))
    last_refresh_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_refresh_status: Mapped[str] = mapped_column(String(32))
    synced_at: Mapped[datetime] = mapped_column(DateTime)


class DomainMetadata(Base):
    __tablename__ = "domain_metadata"

    workspace_id: Mapped[UUID] = mapped_column(primary_key=True)
    approved: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str | None] = mapped_column(Text)
    banner_image_url: Mapped[str | None] = mapped_column(String(1024))
    docs_url: Mapped[str | None] = mapped_column(String(1024))


class ReportMetadata(Base):
    __tablename__ = "report_metadata"

    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("catalog_sync.report_id"), primary_key=True
    )
    summary: Mapped[str | None] = mapped_column(Text)
    documentation_url: Mapped[str | None] = mapped_column(String(1024))


class LineageSource(Base):
    __tablename__ = "lineage_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    icon_url: Mapped[str | None] = mapped_column(String(1024))
    display_order: Mapped[int] = mapped_column(Integer, default=0)


class ReportLineage(Base):
    __tablename__ = "report_lineage"

    report_id: Mapped[UUID] = mapped_column(
        ForeignKey("catalog_sync.report_id"), primary_key=True
    )
    lineage_source_id: Mapped[int] = mapped_column(
        ForeignKey("lineage_sources.id"), primary_key=True
    )

    source: Mapped[LineageSource] = relationship()


class ReportVideo(Base):
    __tablename__ = "report_videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[UUID] = mapped_column(ForeignKey("catalog_sync.report_id"))
    title: Mapped[str] = mapped_column(String(255))
    embed_url: Mapped[str] = mapped_column(String(2048))
    display_order: Mapped[int] = mapped_column(Integer, default=0)
```

- [ ] **Step 4: Run the test to confirm it passes**

```bash
.venv/bin/pytest tests/test_models.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Uncomment the model import in `migrations/env.py`**

Change `# from abi_launchpad import models  # noqa: F401` to active import (drop the leading `#`).

- [ ] **Step 6: Generate the initial Alembic migration**

```bash
cd api
.venv/bin/alembic revision --autogenerate -m "initial catalog + curated metadata tables"
```

Inspect the generated file at `api/migrations/versions/0001_*.py`. Confirm it creates all six tables with the columns above.

- [ ] **Step 7: Commit**

```bash
git add api/src/abi_launchpad/models.py api/tests/test_models.py api/migrations/versions/ api/migrations/env.py
git commit -m "feat(api): orm models for catalog + curated metadata + initial migration"
```

---

### Task 7: ORM models for logging tables + migration

**Files:**
- Modify: `api/src/abi_launchpad/models.py`
- Modify: `api/tests/test_models.py`
- Create: `api/migrations/versions/0002_logging.py` *(generated)*

- [ ] **Step 1: Extend the model test to cover the two new tables**

In `api/tests/test_models.py`, update `expected_tables` to include `"log_events_daily"` and `"log_events_archive"`. Add the new model imports at the top of the file (`LogEventDaily`, `LogEventArchive`).

- [ ] **Step 2: Run the test to confirm it fails**

Expected: ImportError on the new models.

- [ ] **Step 3: Append to `api/src/abi_launchpad/models.py`**

```python
class LogEventDaily(Base):
    __tablename__ = "log_events_daily"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    event_type: Mapped[str] = mapped_column(String(32))  # 'home_view' | 'launch_click'
    user_email: Mapped[str] = mapped_column(String(255), index=True)
    user_display_name: Mapped[str] = mapped_column(String(255))
    workspace_id: Mapped[UUID | None] = mapped_column()
    report_id: Mapped[UUID | None] = mapped_column()
    source_page: Mapped[str | None] = mapped_column(String(32))


class LogEventArchive(Base):
    __tablename__ = "log_events_archive"

    user_email: Mapped[str] = mapped_column(String(255), primary_key=True)
    workspace_id: Mapped[UUID | None] = mapped_column(primary_key=True)
    week_start_date: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    home_view_count: Mapped[int] = mapped_column(Integer, default=0)
    launch_count: Mapped[int] = mapped_column(Integer, default=0)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime)
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
.venv/bin/pytest tests/test_models.py -v
```

- [ ] **Step 5: Generate migration `0002`**

```bash
.venv/bin/alembic revision --autogenerate -m "add logging tables"
```

Inspect the migration; confirm only the two new tables.

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/models.py api/tests/test_models.py api/migrations/versions/
git commit -m "feat(api): logging tables + migration"
```

---

### Task 8: Session middleware + Entra OBO helpers

**Files:**
- Create: `api/src/abi_launchpad/auth/__init__.py`
- Create: `api/src/abi_launchpad/auth/session.py`
- Create: `api/src/abi_launchpad/auth/entra.py`
- Create: `api/tests/auth/__init__.py`
- Create: `api/tests/auth/test_session.py`

- [ ] **Step 1: Write the failing session round-trip test**

`api/tests/auth/test_session.py`:

```python
from fastapi import FastAPI, Request
from starlette.middleware.sessions import SessionMiddleware
from starlette.testclient import TestClient

from abi_launchpad.auth.session import current_user, set_current_user


def build_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(SessionMiddleware, secret_key="x" * 32, https_only=False)

    @app.post("/login")
    def login(request: Request):
        set_current_user(request, email="me@example.com", display_name="Me")
        return {"ok": True}

    @app.get("/whoami")
    def whoami(request: Request):
        user = current_user(request)
        return {"email": user.email, "display_name": user.display_name}

    return app


def test_session_round_trip():
    client = TestClient(build_app())
    client.post("/login")
    response = client.get("/whoami")
    assert response.status_code == 200
    assert response.json() == {"email": "me@example.com", "display_name": "Me"}
```

- [ ] **Step 2: Implement `api/src/abi_launchpad/auth/session.py`**

```python
from dataclasses import dataclass

from fastapi import HTTPException, Request, status


@dataclass(frozen=True, slots=True)
class CurrentUser:
    email: str
    display_name: str


def set_current_user(request: Request, *, email: str, display_name: str) -> None:
    """Persist user identity in the encrypted session cookie."""
    request.session["user"] = {"email": email, "display_name": display_name}


def clear_current_user(request: Request) -> None:
    request.session.pop("user", None)


def current_user(request: Request) -> CurrentUser:
    """FastAPI dependency: pull the user from session or 401."""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not signed in")
    return CurrentUser(email=user["email"], display_name=user["display_name"])
```

Empty `__init__.py` files in both new packages.

- [ ] **Step 3: Run the test to confirm it passes**

```bash
cd api
.venv/bin/pytest tests/auth/test_session.py -v
```

- [ ] **Step 4: Implement `api/src/abi_launchpad/auth/entra.py` (no test yet — exercised in Task 9)**

```python
from typing import Any

import msal

from abi_launchpad.settings import Settings


def build_msal_app(settings: Settings) -> msal.ConfidentialClientApplication:
    return msal.ConfidentialClientApplication(
        client_id=settings.client_id,
        client_credential=settings.client_secret.get_secret_value(),
        authority=f"https://login.microsoftonline.com/{settings.tenant_id}",
    )


def fabric_scopes() -> list[str]:
    return ["https://api.fabric.microsoft.com/.default"]


def acquire_token_on_behalf_of(
    app: msal.ConfidentialClientApplication,
    user_assertion: str,
    scopes: list[str],
) -> dict[str, Any]:
    """Exchange the user's id token for a Fabric access token (OBO)."""
    result = app.acquire_token_on_behalf_of(user_assertion=user_assertion, scopes=scopes)
    if "access_token" not in result:
        raise RuntimeError(f"OBO token acquisition failed: {result.get('error_description')}")
    return result
```

- [ ] **Step 5: Commit**

```bash
git add api/src/abi_launchpad/auth/ api/tests/auth/
git commit -m "feat(api): session helpers + entra OBO scaffolding"
```

---

### Task 9: Auth routes (`/api/auth/login`, `/callback`, `/logout`)

**Files:**
- Create: `api/src/abi_launchpad/routers/__init__.py`
- Create: `api/src/abi_launchpad/routers/auth.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_auth_routes.py`

- [ ] **Step 1: Write the failing redirect test**

`api/tests/test_auth_routes.py`:

```python
from fastapi.testclient import TestClient

from abi_launchpad.main import app


def test_login_redirects_to_microsoft():
    client = TestClient(app)
    response = client.get("/api/auth/login", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert "login.microsoftonline.com" in response.headers["location"]


def test_logout_clears_session_and_redirects_home():
    client = TestClient(app)
    response = client.get("/api/auth/logout", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/"
```

- [ ] **Step 2: Run the test to confirm it fails**

```bash
.venv/bin/pytest tests/test_auth_routes.py -v
```

- [ ] **Step 3: Implement `api/src/abi_launchpad/routers/auth.py`**

```python
import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from abi_launchpad.auth.entra import build_msal_app, fabric_scopes
from abi_launchpad.auth.session import clear_current_user, set_current_user
from abi_launchpad.settings import Settings, get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/login")
def login(request: Request, settings: Settings = Depends(get_settings)) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state

    app_msal = build_msal_app(settings)
    auth_url = app_msal.get_authorization_request_url(
        scopes=fabric_scopes(),
        redirect_uri=settings.redirect_uri,
        state=state,
    )
    return RedirectResponse(auth_url, status_code=302)


@router.get("/callback")
def callback(
    request: Request,
    code: str,
    state: str,
    settings: Settings = Depends(get_settings),
) -> RedirectResponse:
    expected = request.session.pop("oauth_state", None)
    if not expected or expected != state:
        raise HTTPException(status_code=400, detail="state mismatch")

    app_msal = build_msal_app(settings)
    result: dict[str, Any] = app_msal.acquire_token_by_authorization_code(
        code=code,
        scopes=fabric_scopes(),
        redirect_uri=settings.redirect_uri,
    )
    if "id_token_claims" not in result:
        raise HTTPException(status_code=400, detail="token acquisition failed")

    claims = result["id_token_claims"]
    set_current_user(
        request,
        email=claims.get("preferred_username") or claims["email"],
        display_name=claims.get("name") or claims.get("preferred_username"),
    )
    # Cache the user assertion so OBO calls can run during this session.
    request.session["user_assertion"] = result["id_token"]
    return RedirectResponse("/", status_code=302)


@router.get("/logout")
def logout(request: Request) -> RedirectResponse:
    clear_current_user(request)
    request.session.clear()
    return RedirectResponse("/", status_code=302)
```

- [ ] **Step 4: Wire the router and `SessionMiddleware` into `main.py`**

Replace `api/src/abi_launchpad/main.py`:

```python
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from abi_launchpad.routers import auth
from abi_launchpad.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="ABI Launchpad API")

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret.get_secret_value(),
        https_only=False,  # set True in prod via env override
        same_site="lax",
        max_age=60 * 60 * 8,  # 8 hours
    )

    app.include_router(auth.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 5: Run tests**

```bash
.venv/bin/pytest -v
```

The login test will fail unless required env vars are set in the test environment. Add minimal env fixtures to `tests/conftest.py`:

```python
@pytest.fixture(autouse=True)
def fake_env(monkeypatch):
    monkeypatch.setenv("TENANT_ID", "tenant")
    monkeypatch.setenv("CLIENT_ID", "client")
    monkeypatch.setenv("CLIENT_SECRET", "secret")
    monkeypatch.setenv("REDIRECT_URI", "http://localhost:8000/api/auth/callback")
    monkeypatch.setenv("FABRIC_SQL_CONN", "Driver=ODBC;Server=test")
    monkeypatch.setenv("BACKEND_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)
    from abi_launchpad.settings import get_settings
    get_settings.cache_clear()
```

Re-run; expect all green.

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/routers/ api/src/abi_launchpad/main.py api/tests/test_auth_routes.py api/tests/conftest.py
git commit -m "feat(api): /api/auth login + callback + logout"
```

---

### Task 10: `/api/me` endpoint

**Files:**
- Create: `api/src/abi_launchpad/routers/me.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_me.py`

- [ ] **Step 1: Write the failing test**

`api/tests/test_me.py`:

```python
from fastapi.testclient import TestClient

from abi_launchpad.main import app


def test_me_returns_401_when_not_signed_in():
    client = TestClient(app)
    response = client.get("/api/me")
    assert response.status_code == 401


def test_me_returns_user_when_signed_in(authed_client):
    response = authed_client.get("/api/me")
    assert response.status_code == 200
    assert response.json() == {"email": "me@example.com", "display_name": "Me Example"}
```

Add the `authed_client` fixture to `api/tests/conftest.py`:

```python
@pytest.fixture
def authed_client():
    from fastapi.testclient import TestClient

    from abi_launchpad.auth.session import set_current_user
    from abi_launchpad.main import app

    client = TestClient(app)
    # Plant a session by calling a tiny test-only endpoint? Simpler: directly mutate.
    with client as c:
        # Use a side route to seed: we can't easily set session from outside, so
        # instead call a debug seed route that's only registered in tests.
        c.get("/api/health")  # cookie warm-up
        c.cookies.set("session", _build_signed_session(
            {"user": {"email": "me@example.com", "display_name": "Me Example"}}
        ))
        yield c


def _build_signed_session(data: dict) -> str:
    import json
    from itsdangerous import TimestampSigner

    signer = TimestampSigner("x" * 32)
    raw = json.dumps(data).encode()
    return signer.sign(raw).decode()
```

> Note: Starlette's `SessionMiddleware` uses `itsdangerous`. The signature must match `session_secret`. Verify this round-trips against your installed Starlette version; if it doesn't, replace the fixture with a small helper route guarded by `if app.debug`.

- [ ] **Step 2: Run the test to confirm it fails**

```bash
.venv/bin/pytest tests/test_me.py -v
```

- [ ] **Step 3: Implement `api/src/abi_launchpad/routers/me.py`**

```python
from fastapi import APIRouter, Depends

from abi_launchpad.auth.session import CurrentUser, current_user

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("")
def whoami(user: CurrentUser = Depends(current_user)) -> dict[str, str]:
    return {"email": user.email, "display_name": user.display_name}
```

- [ ] **Step 4: Register in `main.py`**

In `create_app()`:

```python
from abi_launchpad.routers import auth, me
...
app.include_router(me.router)
```

- [ ] **Step 5: Run tests, expect 2 passed**

```bash
.venv/bin/pytest tests/test_me.py -v
```

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/routers/me.py api/src/abi_launchpad/main.py api/tests/test_me.py api/tests/conftest.py
git commit -m "feat(api): /api/me endpoint"
```

---

### Task 11: `/api/catalog` endpoint

**Files:**
- Create: `api/src/abi_launchpad/repositories/__init__.py`
- Create: `api/src/abi_launchpad/repositories/catalog.py`
- Create: `api/src/abi_launchpad/routers/catalog.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_catalog.py`

- [ ] **Step 1: Write the failing test (uses a SQLite test DB seeded with rows)**

`api/tests/test_catalog.py`:

```python
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata


@pytest.fixture
async def seeded_session(test_session: AsyncSession):
    ws_a = uuid4()
    ws_b = uuid4()
    test_session.add_all([
        DomainMetadata(workspace_id=ws_a, approved=True),
        DomainMetadata(workspace_id=ws_b, approved=False),  # excluded
        CatalogSync(
            report_id=uuid4(), workspace_id=ws_a, workspace_name="Sales",
            app_url="https://app/sales", report_name="Pipeline",
            report_url="https://app/sales/pipeline",
            last_refresh_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
            last_refresh_status="Completed",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
        CatalogSync(
            report_id=uuid4(), workspace_id=ws_b, workspace_name="Hidden",
            app_url="https://app/hidden", report_name="Should Not Show",
            report_url="https://app/hidden/x",
            last_refresh_at=None, last_refresh_status="Unknown",
            synced_at=datetime(2026, 4, 26, tzinfo=timezone.utc),
        ),
    ])
    await test_session.commit()
    return test_session


async def test_catalog_returns_only_approved_workspaces(authed_client_with_db, seeded_session):
    response = authed_client_with_db.get("/api/catalog")
    assert response.status_code == 200
    body = response.json()
    names = {row["report_name"] for row in body["reports"]}
    assert names == {"Pipeline"}
```

You'll need new fixtures in `tests/conftest.py` (`test_session`, `authed_client_with_db`) that override the `session_dependency` to use the in-memory SQLite engine. Sketch:

```python
@pytest.fixture
async def test_engine():
    from sqlalchemy.ext.asyncio import create_async_engine

    from abi_launchpad.db import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine):
    from sqlalchemy.ext.asyncio import async_sessionmaker

    sessionmaker = async_sessionmaker(test_engine, expire_on_commit=False)
    async with sessionmaker() as session:
        yield session


@pytest.fixture
def authed_client_with_db(test_session, authed_client):
    """Override the DB dependency to use the in-memory test engine."""
    from abi_launchpad.main import app
    from abi_launchpad.dependencies import get_session

    async def _override():
        yield test_session

    app.dependency_overrides[get_session] = _override
    yield authed_client
    app.dependency_overrides.pop(get_session, None)
```

- [ ] **Step 2: Run the test to confirm it fails**

```bash
.venv/bin/pytest tests/test_catalog.py -v
```

- [ ] **Step 3: Add the dependency provider at `api/src/abi_launchpad/dependencies.py`**

```python
from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from abi_launchpad.db import get_engine, get_sessionmaker
from abi_launchpad.settings import Settings, get_settings


_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def _ensure_sessionmaker(settings: Settings) -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        engine = get_engine(settings.fabric_sql_conn.get_secret_value())
        _sessionmaker = get_sessionmaker(engine)
    return _sessionmaker


async def get_session(
    settings: Settings = Depends(get_settings),
) -> AsyncIterator[AsyncSession]:
    sm = _ensure_sessionmaker(settings)
    async with sm() as session:
        yield session
```

- [ ] **Step 4: Implement `api/src/abi_launchpad/repositories/catalog.py`**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import CatalogSync, DomainMetadata


async def list_approved_reports(session: AsyncSession) -> list[CatalogSync]:
    stmt = (
        select(CatalogSync)
        .join(DomainMetadata, DomainMetadata.workspace_id == CatalogSync.workspace_id)
        .where(DomainMetadata.approved.is_(True))
        .order_by(CatalogSync.workspace_name, CatalogSync.report_name)
    )
    return list((await session.execute(stmt)).scalars().all())
```

- [ ] **Step 5: Implement the router at `api/src/abi_launchpad/routers/catalog.py`**

```python
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.catalog import list_approved_reports

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


class CatalogReport(BaseModel):
    report_id: str
    report_name: str
    workspace_id: str
    workspace_name: str


class CatalogResponse(BaseModel):
    reports: list[CatalogReport]


@router.get("", response_model=CatalogResponse)
async def get_catalog(
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> CatalogResponse:
    rows = await list_approved_reports(session)
    return CatalogResponse(
        reports=[
            CatalogReport(
                report_id=str(r.report_id),
                report_name=r.report_name,
                workspace_id=str(r.workspace_id),
                workspace_name=r.workspace_name,
            )
            for r in rows
        ]
    )
```

Register in `main.py` (`app.include_router(catalog.router)`).

- [ ] **Step 6: Run tests, expect green**

```bash
.venv/bin/pytest tests/test_catalog.py -v
```

- [ ] **Step 7: Commit**

```bash
git add api/src/abi_launchpad/repositories/ api/src/abi_launchpad/routers/catalog.py api/src/abi_launchpad/dependencies.py api/src/abi_launchpad/main.py api/tests/test_catalog.py api/tests/conftest.py
git commit -m "feat(api): /api/catalog with approved-workspaces filter"
```

---

### Task 12: `/api/domain/{workspace_id}` endpoint

**Files:**
- Create: `api/src/abi_launchpad/repositories/domain.py`
- Create: `api/src/abi_launchpad/routers/domain.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_domain.py`

- [ ] **Step 1: Write the failing test**

`api/tests/test_domain.py` should seed:
- one approved workspace + `DomainMetadata` (banner, summary, docs_url)
- two reports inside it
- `ReportMetadata` for one report (summary + documentation_url), missing for the other (must still appear)
- two `LineageSource` rows (`CMR`, `ERP`) + `ReportLineage` joining the first report to both
- two `ReportVideo` rows on the first report

Assert the response body contains:
- domain block with name, summary, banner_image_url, docs_url, app_url
- both reports listed
- lineage list on the first report has length 2 in display order
- videos list on the first report has length 2
- second report has empty lineage + empty videos + null summary + null documentation_url

Skip the full body example here; mirror the response model defined below in `domain.py`.

- [ ] **Step 2: Run the test to confirm it fails**

- [ ] **Step 3: Implement `api/src/abi_launchpad/repositories/domain.py`**

```python
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from abi_launchpad.models import (
    CatalogSync,
    DomainMetadata,
    LineageSource,
    ReportLineage,
    ReportMetadata,
    ReportVideo,
)


async def get_domain(
    session: AsyncSession, workspace_id: UUID
) -> tuple[DomainMetadata | None, list[CatalogSync], dict, dict, dict]:
    """Return (domain_metadata, reports, report_metadata_by_id, lineage_by_report,
    videos_by_report)."""
    domain = await session.get(DomainMetadata, workspace_id)
    if not domain or not domain.approved:
        return None, [], {}, {}, {}

    reports = list(
        (
            await session.execute(
                select(CatalogSync)
                .where(CatalogSync.workspace_id == workspace_id)
                .order_by(CatalogSync.report_name)
            )
        ).scalars().all()
    )
    report_ids = [r.report_id for r in reports]

    metadata_rows = list(
        (
            await session.execute(
                select(ReportMetadata).where(ReportMetadata.report_id.in_(report_ids))
            )
        ).scalars().all()
    )
    metadata_by_id = {m.report_id: m for m in metadata_rows}

    lineage_rows = list(
        (
            await session.execute(
                select(ReportLineage, LineageSource)
                .join(LineageSource, LineageSource.id == ReportLineage.lineage_source_id)
                .where(ReportLineage.report_id.in_(report_ids))
                .order_by(LineageSource.display_order)
            )
        ).all()
    )
    lineage_by_report: dict[UUID, list[LineageSource]] = {}
    for _link, source in lineage_rows:
        lineage_by_report.setdefault(_link.report_id, []).append(source)

    video_rows = list(
        (
            await session.execute(
                select(ReportVideo)
                .where(ReportVideo.report_id.in_(report_ids))
                .order_by(ReportVideo.display_order)
            )
        ).scalars().all()
    )
    videos_by_report: dict[UUID, list[ReportVideo]] = {}
    for v in video_rows:
        videos_by_report.setdefault(v.report_id, []).append(v)

    return domain, reports, metadata_by_id, lineage_by_report, videos_by_report
```

- [ ] **Step 4: Implement `api/src/abi_launchpad/routers/domain.py`**

```python
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.domain import get_domain

router = APIRouter(prefix="/api/domain", tags=["domain"])


class LineageOut(BaseModel):
    name: str
    icon_url: str | None


class VideoOut(BaseModel):
    id: int
    title: str
    embed_url: str


class ReportOut(BaseModel):
    report_id: str
    report_name: str
    report_url: str
    last_refresh_at: str | None
    last_refresh_status: str
    summary: str | None
    documentation_url: str | None
    lineage: list[LineageOut]
    videos: list[VideoOut]


class DomainResponse(BaseModel):
    workspace_id: str
    workspace_name: str
    summary: str | None
    banner_image_url: str | None
    docs_url: str | None
    app_url: str
    reports: list[ReportOut]


@router.get("/{workspace_id}", response_model=DomainResponse)
async def get_domain_page(
    workspace_id: UUID,
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> DomainResponse:
    domain, reports, metadata_by_id, lineage_by_report, videos_by_report = await get_domain(
        session, workspace_id
    )
    if not domain or not reports:
        raise HTTPException(status_code=404, detail="domain not found or not approved")

    workspace_name = reports[0].workspace_name
    app_url = reports[0].app_url

    report_payloads: list[ReportOut] = []
    for r in reports:
        meta = metadata_by_id.get(r.report_id)
        report_payloads.append(
            ReportOut(
                report_id=str(r.report_id),
                report_name=r.report_name,
                report_url=r.report_url,
                last_refresh_at=r.last_refresh_at.isoformat() if r.last_refresh_at else None,
                last_refresh_status=r.last_refresh_status,
                summary=meta.summary if meta else None,
                documentation_url=meta.documentation_url if meta else None,
                lineage=[
                    LineageOut(name=s.name, icon_url=s.icon_url)
                    for s in lineage_by_report.get(r.report_id, [])
                ],
                videos=[
                    VideoOut(id=v.id, title=v.title, embed_url=v.embed_url)
                    for v in videos_by_report.get(r.report_id, [])
                ],
            )
        )

    return DomainResponse(
        workspace_id=str(workspace_id),
        workspace_name=workspace_name,
        summary=domain.summary,
        banner_image_url=domain.banner_image_url,
        docs_url=domain.docs_url,
        app_url=app_url,
        reports=report_payloads,
    )
```

Register the router in `main.py`.

- [ ] **Step 5: Run tests, expect green**

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/repositories/domain.py api/src/abi_launchpad/routers/domain.py api/src/abi_launchpad/main.py api/tests/test_domain.py
git commit -m "feat(api): /api/domain/{workspace_id} bundled payload"
```

---

### Task 13: `/api/me/top10` endpoint

**Files:**
- Create: `api/src/abi_launchpad/repositories/logs.py`
- Modify: `api/src/abi_launchpad/routers/me.py`
- Create: `api/tests/test_top10.py`

- [ ] **Step 1: Write the failing test**

Seed `LogEventDaily` rows for two users; for the authed user create launch events on three reports with counts 5/3/1, plus an event 30 days ago that must be excluded. Assert top-10 returns ordered list `[A,B,C]` with launches `[5,3,1]`.

- [ ] **Step 2: Run, confirm failure**

- [ ] **Step 3: Implement `api/src/abi_launchpad/repositories/logs.py`**

```python
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import LogEventDaily


async def top_reports_for_user(
    session: AsyncSession, user_email: str, days: int = 14, limit: int = 10
) -> list[tuple[UUID, int]]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(LogEventDaily.report_id, func.count().label("launches"))
        .where(
            LogEventDaily.user_email == user_email,
            LogEventDaily.event_type == "launch_click",
            LogEventDaily.event_at >= cutoff,
            LogEventDaily.report_id.is_not(None),
        )
        .group_by(LogEventDaily.report_id)
        .order_by(func.count().desc())
        .limit(limit)
    )
    return [(row[0], row[1]) for row in (await session.execute(stmt)).all()]
```

- [ ] **Step 4: Extend `routers/me.py`**

```python
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.logs import top_reports_for_user

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("")
def whoami(user: CurrentUser = Depends(current_user)) -> dict[str, str]:
    return {"email": user.email, "display_name": user.display_name}


class TopReport(BaseModel):
    report_id: str
    launches: int


class Top10Response(BaseModel):
    reports: list[TopReport]


@router.get("/top10", response_model=Top10Response)
async def top10(
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Top10Response:
    rows = await top_reports_for_user(session, user.email)
    return Top10Response(
        reports=[TopReport(report_id=str(rid), launches=count) for rid, count in rows]
    )
```

- [ ] **Step 5: Run tests, expect green**

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/repositories/logs.py api/src/abi_launchpad/routers/me.py api/tests/test_top10.py
git commit -m "feat(api): /api/me/top10 (last 14 days, per user)"
```

---

### Task 14: Logging endpoints (`/api/log/home-view`, `/api/launch/{report_id}`)

**Files:**
- Create: `api/src/abi_launchpad/routers/log.py`
- Create: `api/src/abi_launchpad/routers/launch.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_log.py`
- Create: `api/tests/test_launch.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_log.py`:
- POST `/api/log/home-view` while signed in → 204; row exists in `log_events_daily` with `event_type="home_view"`, `user_email` set, `workspace_id`/`report_id` NULL.
- POST without auth → 401.

`tests/test_launch.py`:
- Seed an approved workspace + a report; GET `/api/launch/{report_id}` while signed in → 302 with `location` matching `report_url`; row written with `event_type="launch_click"`, `report_id`, `workspace_id`.
- GET unknown `report_id` → 404.
- GET while not signed in → 401.
- GET when the report belongs to a non-approved workspace → 404 (don't redirect).

- [ ] **Step 2: Run tests, confirm failure**

- [ ] **Step 3: Implement `api/src/abi_launchpad/routers/log.py`**

```python
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.models import LogEventDaily

router = APIRouter(prefix="/api/log", tags=["log"])


class HomeViewIn(BaseModel):
    source_page: str = "home"


@router.post("/home-view", status_code=status.HTTP_204_NO_CONTENT)
async def log_home_view(
    payload: HomeViewIn,
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    session.add(
        LogEventDaily(
            event_at=datetime.now(timezone.utc),
            event_type="home_view",
            user_email=user.email,
            user_display_name=user.display_name,
            workspace_id=None,
            report_id=None,
            source_page=payload.source_page,
        )
    )
    await session.commit()
```

- [ ] **Step 4: Implement `api/src/abi_launchpad/routers/launch.py`**

```python
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.models import CatalogSync, DomainMetadata, LogEventDaily

router = APIRouter(prefix="/api/launch", tags=["launch"])


@router.get("/{report_id}")
async def launch_report(
    report_id: UUID,
    source: str = "catalog",
    user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> RedirectResponse:
    stmt = (
        select(CatalogSync)
        .join(DomainMetadata, DomainMetadata.workspace_id == CatalogSync.workspace_id)
        .where(CatalogSync.report_id == report_id, DomainMetadata.approved.is_(True))
    )
    report = (await session.execute(stmt)).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="report not found or not approved")

    session.add(
        LogEventDaily(
            event_at=datetime.now(timezone.utc),
            event_type="launch_click",
            user_email=user.email,
            user_display_name=user.display_name,
            workspace_id=report.workspace_id,
            report_id=report.report_id,
            source_page=source,
        )
    )
    await session.commit()

    return RedirectResponse(report.report_url, status_code=302)
```

Register both routers in `main.py`.

- [ ] **Step 5: Run tests, expect green**

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/routers/log.py api/src/abi_launchpad/routers/launch.py api/src/abi_launchpad/main.py api/tests/test_log.py api/tests/test_launch.py
git commit -m "feat(api): /api/log/home-view + /api/launch/{report_id} with server-side write"
```

---

### Task 15: Rate limiting on `/api/log/home-view`

**Files:**
- Modify: `api/src/abi_launchpad/main.py`
- Modify: `api/src/abi_launchpad/routers/log.py`
- Modify: `api/tests/test_log.py`

- [ ] **Step 1: Write the failing test**

Append to `tests/test_log.py`:

```python
def test_home_view_rate_limited(authed_client_with_db):
    for _ in range(60):
        r = authed_client_with_db.post("/api/log/home-view", json={"source_page": "home"})
        assert r.status_code in (204, 429)
    blocked = authed_client_with_db.post("/api/log/home-view", json={"source_page": "home"})
    assert blocked.status_code == 429
```

- [ ] **Step 2: Run, confirm fail**

- [ ] **Step 3: Wire `slowapi` in `main.py`**

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address


def _user_key(request):
    user = request.session.get("user") if hasattr(request, "session") else None
    return user["email"] if user else get_remote_address(request)


limiter = Limiter(key_func=_user_key)
```

In `create_app()`:

```python
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

In `routers/log.py` add the decorator:

```python
from abi_launchpad.main import limiter

@router.post("/home-view", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("60/minute")
async def log_home_view(...): ...
```

(Resolve any circular import by moving `limiter` into a small `api/src/abi_launchpad/limits.py` module if needed.)

- [ ] **Step 4: Run tests, expect green**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(api): rate-limit logging endpoint"
```

---

### Task 16: Security headers (CSP, HSTS) middleware

**Files:**
- Create: `api/src/abi_launchpad/middleware/__init__.py`
- Create: `api/src/abi_launchpad/middleware/security_headers.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_security_headers.py`

- [ ] **Step 1: Write the failing test**

```python
def test_security_headers_present(authed_client_with_db):
    r = authed_client_with_db.get("/api/health")
    assert r.headers["content-security-policy"].startswith("default-src 'self'")
    assert r.headers["strict-transport-security"].startswith("max-age=")
    assert r.headers["x-content-type-options"] == "nosniff"
```

- [ ] **Step 2: Run, confirm fail**

- [ ] **Step 3: Implement `api/src/abi_launchpad/middleware/security_headers.py`**

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "frame-src https://app.powerbi.com https://*.sharepoint.com; "
            "img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "connect-src 'self';",
        )
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response
```

Register in `main.py`:

```python
from abi_launchpad.middleware.security_headers import SecurityHeadersMiddleware
app.add_middleware(SecurityHeadersMiddleware)
```

- [ ] **Step 4: Run tests, expect green**

- [ ] **Step 5: Commit**

```bash
git add api/src/abi_launchpad/middleware/ api/src/abi_launchpad/main.py api/tests/test_security_headers.py
git commit -m "feat(api): CSP/HSTS/no-sniff middleware"
```

---

### Task 17: Weekly rollup job

**Files:**
- Create: `api/src/abi_launchpad/jobs/__init__.py`
- Create: `api/src/abi_launchpad/jobs/rollup.py`
- Modify: `api/src/abi_launchpad/main.py`
- Create: `api/tests/test_rollup.py`

- [ ] **Step 1: Write the failing test**

`tests/test_rollup.py`:

```python
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from abi_launchpad.jobs.rollup import roll_up_week
from abi_launchpad.models import LogEventArchive, LogEventDaily


async def test_rollup_aggregates_and_clears(test_session):
    ws = uuid4()
    monday = datetime(2026, 4, 20, tzinfo=timezone.utc)  # week start
    test_session.add_all([
        LogEventDaily(event_at=monday + timedelta(hours=1), event_type="home_view",
                      user_email="a@x", user_display_name="A"),
        LogEventDaily(event_at=monday + timedelta(hours=2), event_type="launch_click",
                      user_email="a@x", user_display_name="A", workspace_id=ws),
        LogEventDaily(event_at=monday + timedelta(hours=3), event_type="launch_click",
                      user_email="a@x", user_display_name="A", workspace_id=ws),
    ])
    await test_session.commit()

    n_archived = await roll_up_week(test_session, week_start=monday)

    archive = list((await test_session.execute(
        __import__("sqlalchemy").select(LogEventArchive)
    )).scalars().all())
    daily = list((await test_session.execute(
        __import__("sqlalchemy").select(LogEventDaily)
    )).scalars().all())

    assert n_archived >= 2  # one per (user, workspace) — home_view has NULL workspace
    assert daily == []
    assert any(a.launch_count == 2 for a in archive)
```

- [ ] **Step 2: Run, confirm fail**

- [ ] **Step 3: Implement `api/src/abi_launchpad/jobs/rollup.py`**

```python
from datetime import datetime, timedelta

from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.models import LogEventArchive, LogEventDaily


async def roll_up_week(session: AsyncSession, *, week_start: datetime) -> int:
    """Aggregate the week starting `week_start` into LogEventArchive, then hard-delete
    the rolled rows from LogEventDaily. Returns number of archive rows written."""
    week_end = week_start + timedelta(days=7)

    agg_stmt = (
        select(
            LogEventDaily.user_email,
            LogEventDaily.workspace_id,
            func.sum(case((LogEventDaily.event_type == "home_view", 1), else_=0)).label("hv"),
            func.sum(case((LogEventDaily.event_type == "launch_click", 1), else_=0)).label("lc"),
            func.min(LogEventDaily.event_at).label("first_seen"),
            func.max(LogEventDaily.event_at).label("last_seen"),
        )
        .where(LogEventDaily.event_at >= week_start, LogEventDaily.event_at < week_end)
        .group_by(LogEventDaily.user_email, LogEventDaily.workspace_id)
    )
    rows = (await session.execute(agg_stmt)).all()

    for r in rows:
        session.add(
            LogEventArchive(
                user_email=r.user_email,
                workspace_id=r.workspace_id,
                week_start_date=week_start,
                home_view_count=int(r.hv or 0),
                launch_count=int(r.lc or 0),
                first_seen_at=r.first_seen,
                last_seen_at=r.last_seen,
            )
        )

    await session.execute(
        delete(LogEventDaily).where(
            LogEventDaily.event_at >= week_start, LogEventDaily.event_at < week_end
        )
    )
    await session.commit()
    return len(rows)
```

- [ ] **Step 4: Run tests, expect green**

- [ ] **Step 5: Schedule the job**

In `main.py`:

```python
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from abi_launchpad.jobs.rollup import roll_up_week


def _previous_monday(now: datetime) -> datetime:
    # Sunday 23:30 — back to Monday 00:00 of the just-finished week
    days_since_monday = (now.weekday() - 0) % 7
    monday = now - timedelta(days=days_since_monday + 7 if days_since_monday == 6 else 0)
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


async def _run_rollup_now():
    from abi_launchpad.dependencies import _ensure_sessionmaker  # noqa: PLC0415
    from abi_launchpad.settings import get_settings
    sm = _ensure_sessionmaker(get_settings())
    async with sm() as session:
        await roll_up_week(session, week_start=_previous_monday(datetime.now(timezone.utc)))


def _start_scheduler(app):
    settings = get_settings()
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        _run_rollup_now,
        CronTrigger(day_of_week="sun", hour=settings.rollup_cron_hour,
                    minute=settings.rollup_cron_minute),
        id="weekly_rollup",
    )
    scheduler.start()
    app.state.scheduler = scheduler
```

Call `_start_scheduler(app)` at the end of `create_app()`. Make sure to no-op the scheduler under tests (e.g. a `DISABLE_SCHEDULER=1` env in the test fixture).

- [ ] **Step 6: Commit**

```bash
git add api/src/abi_launchpad/jobs/ api/src/abi_launchpad/main.py api/tests/test_rollup.py
git commit -m "feat(api): weekly rollup job (Sun 23:30) + APScheduler wiring"
```

---

## Phase 2 — Frontend

### Task 18: Vite + React + TS scaffold

**Files:**
- Create: `web/package.json`
- Create: `web/tsconfig.json`
- Create: `web/vite.config.ts`
- Create: `web/index.html`
- Create: `web/src/main.tsx`
- Create: `web/src/App.tsx`
- Create: `web/src/styles.css`
- Create: `web/.gitignore`

- [ ] **Step 1: Init the project**

```bash
cd web
npm create vite@latest . -- --template react-ts
```

Accept all defaults. Then:

```bash
npm install
npm install react-router-dom @tanstack/react-query
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom @vitest/ui
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

- [ ] **Step 2: Configure `vite.config.ts`**

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
  build: {
    sourcemap: false,
    outDir: "dist",
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test-setup.ts"],
  },
});
```

- [ ] **Step 3: Configure Tailwind in `tailwind.config.js`**

```js
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {} },
  plugins: [],
};
```

Replace `src/styles.css` body:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

Import it from `src/main.tsx`.

- [ ] **Step 4: Add `src/test-setup.ts`**

```ts
import "@testing-library/jest-dom";
```

- [ ] **Step 5: Smoke test**

```bash
npm run dev
```

Browser at `http://localhost:5173`; the React default page renders.

- [ ] **Step 6: Commit**

```bash
cd ..
git add web/
git commit -m "feat(web): vite + react + ts + tailwind scaffold"
```

---

### Task 19: API client + auth bootstrap hook

**Files:**
- Create: `web/src/api/client.ts`
- Create: `web/src/api/queries.ts`
- Create: `web/src/auth/useCurrentUser.ts`
- Create: `web/src/auth/__tests__/useCurrentUser.test.tsx`

- [ ] **Step 1: Write the failing test**

```tsx
import { describe, it, expect, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useCurrentUser } from "../useCurrentUser";

function wrapper(qc: QueryClient) {
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={qc}>{children}</QueryClientProvider>
  );
}

describe("useCurrentUser", () => {
  it("returns the user when /api/me succeeds", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ email: "me@x", display_name: "Me" }),
    }) as unknown as typeof fetch;

    const qc = new QueryClient();
    const { result } = renderHook(() => useCurrentUser(), { wrapper: wrapper(qc) });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data).toEqual({ email: "me@x", display_name: "Me" });
  });

  it("returns redirectToLogin=true when 401", async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 401 }) as unknown as typeof fetch;

    const qc = new QueryClient();
    const { result } = renderHook(() => useCurrentUser(), { wrapper: wrapper(qc) });

    await waitFor(() => expect(result.current.redirectToLogin).toBe(true));
  });
});
```

- [ ] **Step 2: Implement `web/src/api/client.ts`**

```ts
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { credentials: "include", ...init });
  if (response.status === 401) {
    const err = new Error("unauthorized");
    (err as Error & { status?: number }).status = 401;
    throw err;
  }
  if (!response.ok) {
    throw new Error(`API ${path} failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}
```

- [ ] **Step 3: Implement `web/src/auth/useCurrentUser.ts`**

```ts
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";

export interface CurrentUser {
  email: string;
  display_name: string;
}

export function useCurrentUser() {
  const query = useQuery({
    queryKey: ["me"],
    queryFn: () => apiFetch<CurrentUser>("/api/me"),
    retry: false,
  });
  const redirectToLogin =
    query.isError &&
    (query.error as Error & { status?: number }).status === 401;
  return { ...query, redirectToLogin };
}
```

- [ ] **Step 4: Run tests**

```bash
cd web
npm test
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
cd ..
git add web/src/api/ web/src/auth/
git commit -m "feat(web): api client + useCurrentUser hook"
```

---

### Task 20: App shell + routing + auth gate

**Files:**
- Modify: `web/src/App.tsx`
- Modify: `web/src/main.tsx`
- Create: `web/src/components/TopNav.tsx`
- Create: `web/src/pages/HomePage.tsx`
- Create: `web/src/pages/DomainPage.tsx`
- Create: `web/src/pages/StubPage.tsx`

- [ ] **Step 1: Replace `web/src/main.tsx`**

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import "./styles.css";

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
```

- [ ] **Step 2: Implement `web/src/App.tsx`**

```tsx
import { Route, Routes } from "react-router-dom";
import { useEffect } from "react";
import { useCurrentUser } from "./auth/useCurrentUser";
import TopNav from "./components/TopNav";
import HomePage from "./pages/HomePage";
import DomainPage from "./pages/DomainPage";
import StubPage from "./pages/StubPage";

export default function App() {
  const { data: user, redirectToLogin, isLoading } = useCurrentUser();

  useEffect(() => {
    if (redirectToLogin) {
      window.location.href = "/api/auth/login";
    }
  }, [redirectToLogin]);

  if (isLoading) return <div className="p-6 text-sm text-gray-500">Signing you in…</div>;
  if (!user) return null;

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <TopNav user={user} />
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/domain/:workspaceId" element={<DomainPage />} />
          <Route path="/blog" element={<StubPage title="Blog" />} />
          <Route path="/about" element={<StubPage title="About" />} />
          <Route path="/docs" element={<StubPage title="Documentation" />} />
          <Route path="/game" element={<StubPage title="Game" />} />
          <Route path="/repair" element={<StubPage title="Repair Reports" />} />
        </Routes>
      </main>
    </div>
  );
}
```

- [ ] **Step 3: Implement `web/src/components/TopNav.tsx`**

```tsx
import { Link } from "react-router-dom";
import type { CurrentUser } from "../auth/useCurrentUser";

export default function TopNav({ user }: { user: CurrentUser }) {
  return (
    <header className="border-b border-gray-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3 text-sm">
        <Link to="/" className="font-semibold">ABI Launchpad</Link>
        <nav className="flex gap-4 text-gray-600">
          <Link to="/blog">Blog</Link>
          <Link to="/about">About</Link>
          <Link to="/docs">Docs</Link>
          <Link to="/game">Game</Link>
          <Link to="/repair">Repair</Link>
          <span className="text-gray-400">·</span>
          <span>👤 {user.display_name}</span>
          <a href="/api/auth/logout" className="text-gray-400 hover:underline">Sign out</a>
        </nav>
      </div>
    </header>
  );
}
```

- [ ] **Step 4: Implement `web/src/pages/StubPage.tsx`**

```tsx
export default function StubPage({ title }: { title: string }) {
  return (
    <div className="rounded-md border border-dashed border-gray-300 bg-white p-12 text-center">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="mt-2 text-sm text-gray-500">Coming soon.</p>
    </div>
  );
}
```

- [ ] **Step 5: Stub HomePage + DomainPage with placeholders so the build compiles**

```tsx
// web/src/pages/HomePage.tsx
export default function HomePage() {
  return <div>Home page (implemented in Task 21)</div>;
}
```

```tsx
// web/src/pages/DomainPage.tsx
export default function DomainPage() {
  return <div>Domain page (implemented in Task 22)</div>;
}
```

- [ ] **Step 6: Run dev server and verify the shell renders**

```bash
cd web
npm run dev
```

Visit `http://localhost:5173`. Expect a redirect to `/api/auth/login` (which will 404 if the API isn't running — that's fine; the auth gate is correct).

- [ ] **Step 7: Commit**

```bash
cd ..
git add web/src/
git commit -m "feat(web): app shell + routing + auth gate + secondary route stubs"
```

---

### Task 21: Home page (search + top10 + catalog)

**Files:**
- Modify: `web/src/pages/HomePage.tsx`
- Create: `web/src/pages/__tests__/HomePage.test.tsx`

- [ ] **Step 1: Write the failing test**

```tsx
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import HomePage from "../HomePage";

function renderWithQuery() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("HomePage", () => {
  beforeEach(() => {
    global.fetch = vi.fn((url) => {
      if (String(url).endsWith("/api/catalog")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            reports: [
              { report_id: "r1", report_name: "Sales Pipeline", workspace_id: "w1",
                workspace_name: "Sales" },
              { report_id: "r2", report_name: "Inventory Daily", workspace_id: "w2",
                workspace_name: "Supply Chain" },
            ],
          }),
        });
      }
      if (String(url).endsWith("/api/me/top10")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({ reports: [{ report_id: "r1", launches: 5 }] }),
        });
      }
      if (String(url).endsWith("/api/log/home-view")) {
        return Promise.resolve({ ok: true, status: 204, json: async () => ({}) });
      }
      return Promise.reject(new Error("unexpected fetch"));
    }) as unknown as typeof fetch;
  });

  it("renders catalog rows", async () => {
    renderWithQuery();
    expect(await screen.findByText("Sales Pipeline")).toBeInTheDocument();
    expect(screen.getByText("Inventory Daily")).toBeInTheDocument();
  });

  it("filters catalog by search input (substring on name + workspace)", async () => {
    renderWithQuery();
    await screen.findByText("Sales Pipeline");
    fireEvent.change(screen.getByPlaceholderText(/search/i), {
      target: { value: "supply" },
    });
    expect(screen.queryByText("Sales Pipeline")).not.toBeInTheDocument();
    expect(screen.getByText("Inventory Daily")).toBeInTheDocument();
  });

  it("logs a home_view event on mount", async () => {
    renderWithQuery();
    await waitFor(() =>
      expect(global.fetch).toHaveBeenCalledWith(
        "/api/log/home-view",
        expect.objectContaining({ method: "POST" }),
      ),
    );
  });
});
```

- [ ] **Step 2: Run, confirm fail**

- [ ] **Step 3: Implement `web/src/pages/HomePage.tsx`**

```tsx
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";

interface CatalogReport {
  report_id: string;
  report_name: string;
  workspace_id: string;
  workspace_name: string;
}

interface TopReport {
  report_id: string;
  launches: number;
}

export default function HomePage() {
  const [q, setQ] = useState("");

  const catalogQuery = useQuery({
    queryKey: ["catalog"],
    queryFn: () => apiFetch<{ reports: CatalogReport[] }>("/api/catalog"),
  });

  const topQuery = useQuery({
    queryKey: ["top10"],
    queryFn: () => apiFetch<{ reports: TopReport[] }>("/api/me/top10"),
  });

  useEffect(() => {
    fetch("/api/log/home-view", {
      method: "POST",
      credentials: "include",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ source_page: "home" }),
    }).catch(() => undefined); // best-effort
  }, []);

  const filtered = useMemo(() => {
    const all = catalogQuery.data?.reports ?? [];
    const needle = q.trim().toLowerCase();
    if (!needle) return all;
    return all.filter(
      (r) =>
        r.report_name.toLowerCase().includes(needle) ||
        r.workspace_name.toLowerCase().includes(needle),
    );
  }, [q, catalogQuery.data]);

  const topReports = topQuery.data?.reports ?? [];
  const reportsById = useMemo(() => {
    const m = new Map<string, CatalogReport>();
    for (const r of catalogQuery.data?.reports ?? []) m.set(r.report_id, r);
    return m;
  }, [catalogQuery.data]);

  return (
    <div className="space-y-6">
      <section className="text-center">
        <h1 className="text-2xl font-semibold">Find a report</h1>
        <p className="text-sm text-gray-600">
          Type to filter the catalog by report or app name.
        </p>
      </section>

      <input
        type="search"
        placeholder="🔍 Search reports or apps…"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="w-full rounded-md border border-gray-300 bg-white px-4 py-3 text-base shadow-sm"
      />

      {topReports.length > 0 && (
        <section>
          <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
            Your top 10 · last 14 days
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1">
            {topReports.map((t, i) => {
              const r = reportsById.get(t.report_id);
              if (!r) return null;
              return (
                <Link
                  key={t.report_id}
                  to={`/domain/${r.workspace_id}?from=${r.report_id}`}
                  className="flex-shrink-0 rounded-full border border-gray-300 bg-white px-3 py-1.5
                             text-xs hover:border-gray-400"
                >
                  {i + 1}. {r.report_name}
                </Link>
              );
            })}
          </div>
        </section>
      )}

      <section>
        <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
          Report catalog · {filtered.length} reports
        </div>
        <ul className="flex flex-col gap-1.5">
          {filtered.map((r) => (
            <li key={r.report_id}>
              <Link
                to={`/domain/${r.workspace_id}?from=${r.report_id}`}
                className="flex items-center justify-between rounded-md border border-gray-200
                           bg-white px-4 py-3 hover:border-gray-300"
              >
                <span>
                  <strong className="font-medium">{r.report_name}</strong>{" "}
                  <span className="text-sm text-gray-500">{r.workspace_name}</span>
                </span>
                <span className="text-gray-400">→</span>
              </Link>
            </li>
          ))}
          {filtered.length === 0 && (
            <li className="py-6 text-center text-sm text-gray-500">
              No reports match — try fewer words.
            </li>
          )}
        </ul>
      </section>
    </div>
  );
}
```

- [ ] **Step 4: Run tests, expect green**

- [ ] **Step 5: Commit**

```bash
git add web/src/pages/HomePage.tsx web/src/pages/__tests__/
git commit -m "feat(web): home page with search, top 10 pills, catalog list, home_view logging"
```

---

### Task 22: Domain page (banner, launch app, report rows, videos, lineage, ?from highlight)

**Files:**
- Modify: `web/src/pages/DomainPage.tsx`
- Create: `web/src/pages/__tests__/DomainPage.test.tsx`

- [ ] **Step 1: Write the failing test**

Cover:
- Banner renders the workspace name + summary.
- A "Launch App" link points at `app_url`.
- Each report row's name is a hyperlink to `/api/launch/{report_id}` (a real `<a>` so the server-side log + 302 path works on click).
- Lineage chips render for the first report.
- Top 5 videos render; the rest are hidden behind a "see all" link.
- When the URL contains `?from=<report_id>`, that row gets the `data-highlighted="true"` attribute (a stable test hook).

(Use `MemoryRouter` with `initialEntries={['/domain/W1?from=R1']}`.)

- [ ] **Step 2: Run, confirm fail**

- [ ] **Step 3: Implement `web/src/pages/DomainPage.tsx`**

```tsx
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";

interface Lineage { name: string; icon_url: string | null }
interface Video { id: number; title: string; embed_url: string }
interface Report {
  report_id: string;
  report_name: string;
  report_url: string;
  last_refresh_at: string | null;
  last_refresh_status: string;
  summary: string | null;
  documentation_url: string | null;
  lineage: Lineage[];
  videos: Video[];
}
interface DomainPayload {
  workspace_id: string;
  workspace_name: string;
  summary: string | null;
  banner_image_url: string | null;
  docs_url: string | null;
  app_url: string;
  reports: Report[];
}

const VIDEO_PREVIEW_COUNT = 5;

export default function DomainPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const [searchParams] = useSearchParams();
  const fromReportId = searchParams.get("from");

  const { data, isLoading, error } = useQuery({
    queryKey: ["domain", workspaceId],
    queryFn: () => apiFetch<DomainPayload>(`/api/domain/${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const highlightedRowRef = useRef<HTMLLIElement | null>(null);
  const [openVideoId, setOpenVideoId] = useState<number | null>(null);

  useEffect(() => {
    if (highlightedRowRef.current) {
      highlightedRowRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [data]);

  if (isLoading) return <div className="text-sm text-gray-500">Loading…</div>;
  if (error || !data) return <div className="text-sm text-red-600">Failed to load.</div>;

  return (
    <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
      <div
        className="flex flex-col justify-end p-7 text-white"
        style={{
          minHeight: 130,
          background: data.banner_image_url
            ? `url(${data.banner_image_url}) center/cover`
            : "linear-gradient(135deg,#3a5fcd,#7b9eef)",
        }}
      >
        <div className="text-xs uppercase tracking-widest opacity-80">Domain</div>
        <h1 className="text-2xl font-semibold">{data.workspace_name}</h1>
        {data.summary && <p className="mt-1 text-sm opacity-90">{data.summary}</p>}
      </div>

      <div className="flex items-center justify-between border-b border-gray-200 bg-gray-50 px-7 py-4">
        <div className="text-xs text-gray-600">
          {data.reports.length} reports
        </div>
        <a
          href={data.app_url}
          className="rounded-md bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          ▶ Launch App
        </a>
      </div>

      <ul>
        {data.reports.map((r) => {
          const highlighted = r.report_id === fromReportId;
          return (
            <li
              key={r.report_id}
              data-highlighted={highlighted}
              ref={highlighted ? highlightedRowRef : undefined}
              className={
                "border-b border-gray-100 px-7 py-5 transition-colors duration-[2000ms] " +
                (highlighted ? "bg-yellow-100" : "bg-white")
              }
              onAnimationEnd={() => undefined}
            >
              <div className="flex items-start justify-between gap-6">
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={`/api/launch/${r.report_id}?source=catalog`}
                      className="text-base font-semibold text-blue-700 hover:underline"
                    >
                      {r.report_name}
                    </a>
                    {r.lineage.map((l) => (
                      <span
                        key={l.name}
                        className="rounded bg-gray-200 px-2 py-0.5 text-[11px] text-gray-700"
                      >
                        {l.name}
                      </span>
                    ))}
                    <RefreshStatus status={r.last_refresh_status} at={r.last_refresh_at} />
                  </div>
                  {r.summary && (
                    <div className="mt-1 text-sm text-gray-600">{r.summary}</div>
                  )}
                  {r.documentation_url && (
                    <a
                      href={r.documentation_url}
                      className="mt-1 inline-block text-xs text-blue-600 hover:underline"
                    >
                      Documentation →
                    </a>
                  )}
                </div>

                <div className="w-[280px] flex-shrink-0">
                  <div className="text-[11px] uppercase tracking-wider text-gray-500">
                    Training videos
                  </div>
                  <ul className="mt-1 flex flex-col gap-1">
                    {r.videos.slice(0, VIDEO_PREVIEW_COUNT).map((v) => (
                      <li key={v.id}>
                        {openVideoId === v.id ? (
                          <iframe
                            src={v.embed_url}
                            title={v.title}
                            className="h-44 w-full rounded border border-gray-200"
                          />
                        ) : (
                          <button
                            onClick={() => setOpenVideoId(v.id)}
                            className="w-full rounded border border-gray-200 px-2 py-2 text-left
                                       text-xs hover:border-gray-300"
                          >
                            ▶ {v.title}
                          </button>
                        )}
                      </li>
                    ))}
                    {r.videos.length === 0 && (
                      <li className="text-xs text-gray-500">No videos yet.</li>
                    )}
                    {r.videos.length > VIDEO_PREVIEW_COUNT && data.docs_url && (
                      <li className="text-right text-xs text-gray-600">
                        + {r.videos.length - VIDEO_PREVIEW_COUNT} more ·{" "}
                        <a
                          href={`${data.docs_url}?report=${r.report_id}`}
                          className="text-blue-600 hover:underline"
                        >
                          see all in Docs →
                        </a>
                      </li>
                    )}
                  </ul>
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function RefreshStatus({ status, at }: { status: string; at: string | null }) {
  const ok = status === "Completed";
  return (
    <span className={`text-xs ${ok ? "text-green-700" : "text-red-700"}`}>
      ● {ok ? "refresh OK" : "FAILED"}
      {at && ` · ${new Date(at).toLocaleString()}`}
    </span>
  );
}
```

- [ ] **Step 4: Run tests, expect green**

- [ ] **Step 5: Verify the highlight effect manually**

```bash
cd web
npm run dev
```

(With API running on :8000) navigate to `/domain/<id>?from=<report_id>` in a browser; the matching row should be tinted yellow and scroll into view.

- [ ] **Step 6: Commit**

```bash
cd ..
git add web/src/pages/DomainPage.tsx web/src/pages/__tests__/DomainPage.test.tsx
git commit -m "feat(web): domain page with banner, launch app, lineage, videos, ?from highlight"
```

---

## Phase 3 — Fabric sync notebook

### Task 23: Nightly Fabric sync notebook

**Files:**
- Create: `fabric/sync_catalog.py` (importable module — easier to unit-test than `.ipynb`)
- Create: `fabric/notebooks/sync_catalog.ipynb` (thin notebook wrapper)
- Create: `fabric/tests/test_sync_catalog.py`
- Create: `fabric/pyproject.toml`

> The notebook hosts the cron-style nightly job inside the Fabric workspace (Fabric Data Pipelines schedule the notebook). Keep the actual logic in plain `.py` so it's testable.

- [ ] **Step 1: Write `fabric/pyproject.toml`**

```toml
[project]
name = "abi-launchpad-fabric"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "httpx>=0.27",
  "msal>=1.30",
  "sqlalchemy>=2.0",
  "pyodbc>=5.1",
]

[dependency-groups]
dev = ["pytest>=8.2"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Write the failing test**

`fabric/tests/test_sync_catalog.py`:

```python
from datetime import datetime, timezone
from uuid import uuid4

from fabric.sync_catalog import build_upsert_rows


def test_build_upsert_rows_filters_unapproved_and_published_only():
    approved_workspace_ids = {uuid4()}
    fabric_response = {
        "workspaces": [
            {
                "id": str(next(iter(approved_workspace_ids))),
                "name": "Sales",
                "app_id": "app-1",
                "app_url": "https://app/sales",
                "reports": [
                    {
                        "id": "r1", "name": "Pipeline",
                        "report_url": "https://app/sales/pipeline",
                        "last_refresh_at": "2026-04-26T06:00:00Z",
                        "last_refresh_status": "Completed",
                    }
                ],
            },
            # Workspace not in approved set: must be skipped.
            {
                "id": str(uuid4()), "name": "Hidden",
                "app_id": "app-2", "app_url": "https://app/hidden",
                "reports": [
                    {"id": "r2", "name": "Should not appear",
                     "report_url": "x", "last_refresh_at": None,
                     "last_refresh_status": "Unknown"}
                ],
            },
            # Workspace in approved set but no published app.
            {
                "id": str(next(iter(approved_workspace_ids))),
                "name": "OrphanWS", "app_id": None, "app_url": None,
                "reports": [
                    {"id": "r3", "name": "No app skipped",
                     "report_url": "x", "last_refresh_at": None,
                     "last_refresh_status": "Unknown"}
                ],
            },
        ],
    }

    rows = build_upsert_rows(fabric_response, approved_workspace_ids,
                             now=datetime(2026, 4, 26, tzinfo=timezone.utc))

    names = {r["report_name"] for r in rows}
    assert names == {"Pipeline"}
```

- [ ] **Step 3: Run, confirm fail**

- [ ] **Step 4: Implement `fabric/sync_catalog.py`**

```python
from datetime import datetime
from typing import Any
from uuid import UUID


def build_upsert_rows(
    fabric_response: dict[str, Any],
    approved_workspace_ids: set[UUID],
    *,
    now: datetime,
) -> list[dict[str, Any]]:
    """Flatten the Fabric REST response into rows ready for `catalog_sync`.
    Skips unapproved workspaces and workspaces without a published Power BI App."""
    rows: list[dict[str, Any]] = []
    for ws in fabric_response.get("workspaces", []):
        ws_id = UUID(ws["id"])
        if ws_id not in approved_workspace_ids:
            continue
        if not ws.get("app_id") or not ws.get("app_url"):
            continue
        for report in ws.get("reports", []):
            rows.append({
                "report_id": report["id"],
                "workspace_id": str(ws_id),
                "workspace_name": ws["name"],
                "app_url": ws["app_url"],
                "report_name": report["name"],
                "report_url": report["report_url"],
                "last_refresh_at": report.get("last_refresh_at"),
                "last_refresh_status": report.get("last_refresh_status", "Unknown"),
                "synced_at": now.isoformat(),
            })
    return rows


def fetch_fabric_catalog(access_token: str) -> dict[str, Any]:
    """Live call to the Fabric REST API. Stub the actual endpoint paths to your tenant.

    The minimum needed:
      - GET /v1/workspaces
      - GET /v1/workspaces/{id}/items?type=Report
      - GET /v1/workspaces/{id}/apps
      - For each report: most recent refresh status

    Returns the bag-of-workspaces shape consumed by `build_upsert_rows`.
    """
    raise NotImplementedError(
        "Fill in once you have a confirmed list of Fabric REST endpoints for your tenant. "
        "Until then, run sync end-to-end against a hand-crafted JSON fixture."
    )


def upsert_catalog_sync(rows: list[dict[str, Any]], conn_str: str) -> None:
    """Replace-all strategy: simplest correct nightly behaviour."""
    import pyodbc

    with pyodbc.connect(conn_str) as cn:
        cur = cn.cursor()
        cur.execute("DELETE FROM catalog_sync;")
        cur.executemany(
            """INSERT INTO catalog_sync
               (report_id, workspace_id, workspace_name, app_url, report_name, report_url,
                last_refresh_at, last_refresh_status, synced_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    r["report_id"], r["workspace_id"], r["workspace_name"], r["app_url"],
                    r["report_name"], r["report_url"], r["last_refresh_at"],
                    r["last_refresh_status"], r["synced_at"],
                )
                for r in rows
            ],
        )
        cn.commit()
```

- [ ] **Step 5: Add a thin notebook wrapper**

`fabric/notebooks/sync_catalog.ipynb` — single cell:

```python
# Cell 1
from datetime import datetime, timezone
from uuid import UUID

from fabric.sync_catalog import build_upsert_rows, fetch_fabric_catalog, upsert_catalog_sync

# Configure these in the Fabric notebook environment:
APPROVED = {UUID(x) for x in get_secret("APPROVED_WORKSPACE_IDS").split(",")}
TOKEN = get_secret("FABRIC_TOKEN")
CONN  = get_secret("FABRIC_SQL_CONN")

resp = fetch_fabric_catalog(TOKEN)
rows = build_upsert_rows(resp, APPROVED, now=datetime.now(timezone.utc))
upsert_catalog_sync(rows, CONN)
print(f"upserted {len(rows)} rows")
```

(Fabric exposes `get_secret`/notebook utility globals; check your tenant's helpers.)

- [ ] **Step 6: Run tests, expect green**

```bash
cd fabric
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -v
```

- [ ] **Step 7: Commit**

```bash
cd ..
git add fabric/
git commit -m "feat(fabric): nightly catalog_sync notebook + tested row builder"
```

---

## Phase 4 — Wiki updates + integration

### Task 24: Update the wiki to reflect implementation

**Files:**
- Modify: `docs/wiki/README.md`
- Modify: each touched feature page

- [ ] **Step 1: Update each feature page's `Status:` and `Last reviewed:` fields**

For every wiki page touched by this iteration (architecture, data-model, home-page, domain-page, logging-and-rollup, security-and-it):

- Set `Status:` to `shipped (iter 1)`.
- Update `Last reviewed:` to today's date.
- Append an "Implementation pointers" section linking to the relevant code paths (e.g. `api/src/abi_launchpad/routers/catalog.py`, `web/src/pages/HomePage.tsx`).

- [ ] **Step 2: Add a row to `docs/wiki/decisions/`**

Create `docs/wiki/decisions/2026-04-26-rate-limit-and-csp.md` summarising:
- 60 req/min/user on logging endpoint.
- The exact CSP header values shipped.
- Cookie flags chosen.

This is the durable record of the security knobs in case anyone questions them later.

- [ ] **Step 3: Update `docs/wiki/README.md` decisions table**

Add the row for the new ADR.

- [ ] **Step 4: Commit**

```bash
git add docs/wiki/
git commit -m "docs: update wiki to reflect iter 1 implementation"
```

---

### Task 25: End-to-end smoke test

**Files:**
- Create: `scripts/dev.sh`
- Create: `docs/wiki/running-locally.md`

- [ ] **Step 1: Write `scripts/dev.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

# Run the API and the web dev server side-by-side.
( cd api && .venv/bin/uvicorn abi_launchpad.main:app --reload --port 8000 ) &
API_PID=$!
( cd web && npm run dev ) &
WEB_PID=$!

trap "kill $API_PID $WEB_PID" EXIT
wait
```

```bash
chmod +x scripts/dev.sh
```

- [ ] **Step 2: Write `docs/wiki/running-locally.md`**

```markdown
# Running ABI Launchpad locally

**Purpose:** local-dev quickstart.
**Status:** shipped.
**Last reviewed:** 2026-04-26.

## Prereqs

- Python 3.12 with `venv` available
- Node 20+, `npm`
- An `.env` populated from `.env.example` (Entra app, Fabric SQL conn)
- Local SQLite is used for tests; prod uses the Fabric SQL endpoint

## First run

```bash
cd api
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
cd ../web && npm install
```

## Run both servers

```bash
./scripts/dev.sh
```

Visit http://localhost:5173. The Vite dev server proxies `/api/*` to http://localhost:8000.

## Tests

```bash
( cd api && .venv/bin/pytest )
( cd web && npm test )
```
```

- [ ] **Step 3: Manual smoke**

With `.env` populated and the Fabric SQL tables created via Alembic:

```bash
cd api && .venv/bin/alembic upgrade head
cd ..
./scripts/dev.sh
```

In the browser:

1. Hit `/`. Expect a redirect to Entra. Sign in.
2. After redirect home, expect:
   - Search input, top-10 row (empty on first run), catalog list populated from `catalog_sync`.
3. Click any catalog row. Expect to land on `/domain/<id>?from=<report_id>`. Confirm the row is highlighted and scrolled into view.
4. Click a report-name link in the list. Expect a 302 to Power BI; a `launch_click` row appears in `log_events_daily`.
5. Force a Sunday-23:30 run by calling the rollup directly: `cd api && .venv/bin/python -c "import asyncio; from abi_launchpad.main import _run_rollup_now; asyncio.run(_run_rollup_now())"`. Confirm `log_events_daily` is empty and `log_events_archive` has rows.

- [ ] **Step 4: Commit**

```bash
git add scripts/ docs/wiki/running-locally.md
git commit -m "docs: dev quickstart + smoke checklist"
```

---

## Self-review (run after writing — already executed)

- **Spec coverage** — every wiki page has at least one task that implements its behaviour: home page (Task 21), domain page (Task 22), logging + rollup (14, 15, 17), security (16), data model (6, 7), architecture (3–9), Fabric sync (23), wiki upkeep (24).
- **Placeholder scan** — no "TBD"/"TODO"/"appropriate" hand-waves left in code steps. The one explicit `NotImplementedError` (in `fetch_fabric_catalog`) is intentional and documented; tenant-specific REST endpoints can't be hand-written without the user's tenant.
- **Type consistency** — `CurrentUser`, `CatalogReport`, `DomainResponse`, `LogEventDaily`, `roll_up_week(week_start=...)` are referenced consistently across tasks.
- **No retries on rollup failure** — matches the wiki ("log + surface to ops; do not retry blindly").

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-04-26-abi-launchpad-iter1.md`. Two execution options:**

1. **Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration. Good for a 25-task plan: each task is self-contained, the reviews catch drift early.
2. **Inline Execution** — Execute tasks in this session using `executing-plans`, batch execution with checkpoints for review. Faster but the session context fills up after ~10 tasks.

**Which approach?**
