import logging
import smtplib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select

from app.core.rate_limit import RateLimiter
from app.models import EmailToken, UserSession
from app.services import email as email_service
from app.services.email import OutgoingEmail, SmtpEmailSender, deliver
from tests.conftest import ORIGIN, make_settings
from tests.helpers import PASSWORD, create_user, login, register, register_payload, last_token

UNSAFE = [
    ("post", "/auth/register"),
    ("post", "/auth/login"),
    ("post", "/auth/logout"),
    ("post", "/auth/forgot-password"),
    ("post", "/users/me/delete"),
]


@pytest.mark.parametrize(("method", "path"), UNSAFE)
def test_unsafe_methods_without_origin_are_rejected(client, method, path):
    bare = TestClient(client.app)
    response = getattr(bare, method)(path, json={})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "untrusted_origin"


@pytest.mark.parametrize(("method", "path"), UNSAFE)
def test_unsafe_methods_from_foreign_origin_are_rejected(client, method, path):
    response = getattr(client, method)(path, json={}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "untrusted_origin"


def test_csrf_does_not_leak_via_logged_in_cookie(client):
    create_user(client)
    login(client)
    forged = client.post(
        "/users/me/delete", json={"password": PASSWORD}, headers={"Origin": "https://evil.example"}
    )
    assert forged.status_code == 403
    assert client.get("/users/me").status_code == 200


def test_safe_methods_do_not_require_origin(client):
    assert TestClient(client.app).get("/health/live").status_code == 200
    assert TestClient(client.app).get("/users/me").status_code == 401


def test_auth_responses_are_not_cacheable(client):
    create_user(client)
    assert "no-store" in login(client).headers["cache-control"]
    assert "no-store" in client.get("/users/me").headers["cache-control"]
    assert "no-store" in TestClient(client.app).get("/users/me").headers["cache-control"]


def test_tokens_are_stored_hashed_only(client, db):
    register(client)
    raw_verify = last_token(client)
    client.post("/auth/verify-email", json={"token": raw_verify})
    login(client)
    raw_session = client.cookies.get("aprovaia_session")
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    raw_reset = last_token(client)

    stored = {s.token_hash for s in db.scalars(select(UserSession))}
    stored |= {t.token_hash for t in db.scalars(select(EmailToken))}
    for raw in (raw_verify, raw_session, raw_reset):
        assert raw not in stored


def test_password_is_stored_as_argon2_hash(client, db):
    from app.models import User

    register(client)
    password_hash = db.scalar(select(User)).password_hash
    assert password_hash.startswith("$argon2")
    assert PASSWORD not in password_hash


def test_login_rate_limit_per_email(client):
    create_user(client)
    for _ in range(5):
        assert login(client, password="senha-errada-123").status_code == 401
    blocked = login(client, password="senha-errada-123")
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "rate_limited"
    assert int(blocked.headers["retry-after"]) > 0
    # mesmo a senha correta fica bloqueada durante a janela
    assert login(client).status_code == 429


def test_register_rate_limit_per_ip(client):
    for index in range(10):
        assert register(client, f"aluno{index}@example.com").status_code == 202
    assert register(client, "aluno99@example.com").status_code == 429


def test_email_endpoints_rate_limit_per_address(client):
    for _ in range(3):
        assert client.post("/auth/forgot-password", json={"email": "x@example.com"}).status_code == 202
    assert client.post("/auth/forgot-password", json={"email": "x@example.com"}).status_code == 429


def test_change_password_attempts_are_rate_limited(client):
    create_user(client)
    login(client)
    body = {"current_password": "errada-errada-1", "new_password": "nova-senha-forte-1"}
    for _ in range(5):
        assert client.post("/users/me/change-password", json=body).status_code == 400
    assert client.post("/users/me/change-password", json=body).status_code == 429


def test_rate_limit_can_be_disabled(tmp_path):
    from app.db.base import Base
    from app.main import create_app

    app = create_app(make_settings(tmp_path, rate_limit_enabled=False))
    Base.metadata.create_all(app.state.database_engine)
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        for _ in range(8):
            assert login(client, password="senha-errada-123").status_code == 401


def test_rate_limiter_sliding_window_with_fake_clock():
    now = [0.0]
    limiter = RateLimiter(2, 60, clock=lambda: now[0])
    assert limiter.allow("a") and limiter.allow("a")
    assert not limiter.allow("a")
    assert limiter.allow("b")  # chaves independentes
    now[0] = 61
    assert limiter.allow("a")


def test_validation_errors_do_not_echo_password(client):
    response = client.post("/auth/login", json={"email": "a@example.com", "password": "x", "extra": 1})
    assert response.status_code == 422
    assert "uma-senha" not in response.text


def test_register_payload_rejects_unknown_fields(client):
    payload = register_payload(status="suspended")
    assert client.post("/auth/register", json=payload).status_code == 422


# ---- configuração ----

def _deployed(tmp_path: Path, **overrides):  # noqa: ANN202, ANN003
    values = {
        "_env_file": None,
        "environment": "staging",
        "database_url": f"sqlite:///{tmp_path / 'x.db'}",
        "cors_origins": ["https://app.example.com"],
        "frontend_base_url": "https://app.example.com",
        "email_backend": "smtp",
        "smtp_host": "smtp.example.com",
    }
    values.update(overrides)
    from app.core.config import Settings

    return Settings(**values)


def test_deployed_settings_default_to_secure_cookie(tmp_path):
    assert _deployed(tmp_path).cookie_secure is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"session_cookie_secure": False},
        {"email_backend": "console"},
        {"smtp_host": None},
        {"frontend_base_url": "http://app.example.com"},
    ],
)
def test_deployed_settings_reject_insecure_auth_config(tmp_path, overrides):
    with pytest.raises(ValidationError):
        _deployed(tmp_path, **overrides)


def test_samesite_none_requires_secure_cookie(tmp_path):
    with pytest.raises(ValidationError):
        make_settings(tmp_path, session_cookie_samesite="none")
    assert make_settings(tmp_path, session_cookie_samesite="none", session_cookie_secure=True)


def test_session_ttl_is_bounded(tmp_path):
    with pytest.raises(ValidationError):
        make_settings(tmp_path, session_ttl_days=0)
    with pytest.raises(ValidationError):
        make_settings(tmp_path, session_ttl_days=365)


# ---- e-mail ----

class _FakeSMTP:
    instances: list["_FakeSMTP"] = []

    def __init__(self, host, port, timeout=None, context=None):  # noqa: ANN001
        self.host, self.port, self.context = host, port, context
        self.started_tls = False
        self.logged_in = None
        self.sent = []
        _FakeSMTP.instances.append(self)

    def __enter__(self):  # noqa: ANN204
        return self

    def __exit__(self, *args):  # noqa: ANN002
        return False

    def starttls(self, context=None):  # noqa: ANN001
        self.started_tls = True

    def login(self, user, password):  # noqa: ANN001
        self.logged_in = (user, password)

    def send_message(self, message):  # noqa: ANN001
        self.sent.append(message)


def test_smtp_sender_uses_starttls_and_credentials(tmp_path, monkeypatch):
    _FakeSMTP.instances.clear()
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)
    settings = _deployed(
        tmp_path, smtp_port=587, smtp_username="user", smtp_password="s3cret", email_from="Aprova.ia <no-reply@example.com>"
    )
    SmtpEmailSender(settings).send(OutgoingEmail("a@example.com", "Assunto", "Corpo"))

    server = _FakeSMTP.instances[0]
    assert server.started_tls and server.logged_in == ("user", "s3cret")
    message = server.sent[0]
    assert message["To"] == "a@example.com" and message["Subject"] == "Assunto"


def test_smtp_sender_uses_implicit_tls_on_port_465(tmp_path, monkeypatch):
    _FakeSMTP.instances.clear()
    monkeypatch.setattr(smtplib, "SMTP_SSL", _FakeSMTP)
    SmtpEmailSender(_deployed(tmp_path, smtp_port=465)).send(OutgoingEmail("a@example.com", "S", "C"))
    server = _FakeSMTP.instances[0]
    assert server.port == 465 and not server.started_tls


def test_deliver_swallows_failures_without_logging_recipient_or_body(caplog):
    class Boom:
        def send(self, message):  # noqa: ANN001
            raise ConnectionRefusedError("a@example.com corpo-secreto")

    with caplog.at_level(logging.ERROR, logger="aprovaia.email"):
        deliver(Boom(), OutgoingEmail("a@example.com", "S", "corpo-secreto"))

    assert "ConnectionRefusedError" in caplog.text
    assert "a@example.com" not in caplog.text and "corpo-secreto" not in caplog.text


def test_email_links_point_to_frontend(tmp_path):
    settings = make_settings(tmp_path)
    mail = email_service.verification_email(settings, "a@example.com", "Ana", "TOK")
    assert f"{ORIGIN}/verificar-email?token=TOK" in mail.body
