import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect

BACKEND = Path(__file__).resolve().parent.parent


def _alembic(url: str, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": url, "ENVIRONMENT": "test"}
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        cwd=BACKEND, env=env, check=True, capture_output=True, text=True,
    )


def test_migrations_upgrade_check_and_downgrade(tmp_path):
    url = f"sqlite:///{tmp_path / 'migr.db'}"
    _alembic(url, "upgrade", "head")
    tables = set(inspect(create_engine(url)).get_table_names())
    assert {"users", "user_sessions", "email_tokens", "age_refusal_counters"} <= tables

    _alembic(url, "check")  # modelos e migrations sincronizados

    _alembic(url, "downgrade", "20261130_0001")
    tables = set(inspect(create_engine(url)).get_table_names())
    assert "users" not in tables

    _alembic(url, "upgrade", "head")
    _alembic(url, "downgrade", "base")
