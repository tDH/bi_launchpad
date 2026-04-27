import pytest


@pytest.fixture
def sqlite_url() -> str:
    """In-memory SQLite for fast unit tests."""
    return "sqlite+aiosqlite:///:memory:"
