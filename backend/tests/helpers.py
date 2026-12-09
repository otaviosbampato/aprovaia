import re
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.services.auth import brazil_today

PASSWORD = "uma-senha-segura-123"


def adult_birth_date() -> str:
    return (brazil_today() - timedelta(days=365 * 30)).isoformat()


def years_ago(years: int, today: date | None = None) -> date:
    today = today or brazil_today()
    try:
        return today.replace(year=today.year - years)
    except ValueError:
        return today.replace(year=today.year - years, day=28)


def register_payload(email: str = "aluno@example.com", **overrides) -> dict:  # noqa: ANN003
    payload = {
        "email": email,
        "password": PASSWORD,
        "full_name": "Maria Souza",
        "birth_date": adult_birth_date(),
        "accept_terms": True,
        "declare_adult": True,
    }
    payload.update(overrides)
    return payload


def last_email(client: TestClient):  # noqa: ANN201
    return client.app.state.email_sender.sent[-1]


def last_token(client: TestClient) -> str:
    match = re.search(r"token=([\w-]+)", last_email(client).body)
    assert match, "nenhum token no último e-mail"
    return match.group(1)


def register(client: TestClient, email: str = "aluno@example.com", **overrides):  # noqa: ANN003, ANN201
    return client.post("/auth/register", json=register_payload(email, **overrides))


def create_user(
    client: TestClient, email: str = "aluno@example.com", verify: bool = True
) -> str:
    assert register(client, email).status_code == 202
    if verify:
        response = client.post("/auth/verify-email", json={"token": last_token(client)})
        assert response.status_code == 200
    return email


def login(client: TestClient, email: str = "aluno@example.com", password: str = PASSWORD):  # noqa: ANN201
    return client.post("/auth/login", json={"email": email, "password": password})
