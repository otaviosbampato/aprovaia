from collections.abc import Generator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)


def get_db(request: Request) -> Generator[Session, None, None]:
    session_factory = sessionmaker(bind=request.app.state.database_engine, expire_on_commit=False)
    with session_factory() as session:
        yield session
