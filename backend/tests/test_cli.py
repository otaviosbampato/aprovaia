from sqlalchemy import func, select

from app import cli
from app.models import User, UserSession
from tests.helpers import create_user, login


def test_cli_suspend_and_delete(client, db, settings):
    create_user(client)
    login(client)

    assert cli.run(["suspend-user", "ALUNO@example.com"], settings) == 0
    db.expire_all()
    assert db.scalar(select(User)).status == "suspended"
    assert db.scalar(select(func.count()).select_from(UserSession)) == 0

    assert cli.run(["delete-user", "aluno@example.com"], settings) == 0
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_cli_unknown_user(client, settings):
    assert cli.run(["suspend-user", "ninguem@example.com"], settings) == 1
