"""Operações administrativas mínimas: python -m app.cli {suspend-user|delete-user} EMAIL"""

import argparse
import sys

from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.db.session import create_database_engine
from app.services.auth import get_user_by_email, suspend_user


def run(argv: list[str], settings: Settings | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    parser.add_argument("command", choices=["suspend-user", "delete-user"])
    parser.add_argument("email")
    args = parser.parse_args(argv)

    engine = create_database_engine((settings or get_settings()).database_url)
    try:
        with sessionmaker(bind=engine, expire_on_commit=False)() as db:
            user = get_user_by_email(db, args.email.strip().lower())
            if user is None:
                print("Usuário não encontrado.", file=sys.stderr)
                return 1
            if args.command == "suspend-user":
                suspend_user(db, user)
                print("Conta suspensa e sessões encerradas.")
            else:
                db.delete(user)
                db.commit()
                print("Conta e dados vinculados excluídos.")
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
