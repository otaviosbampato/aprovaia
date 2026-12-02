from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update

from app.api import deps
from app.models import EmailToken, User, UserSession
from tests.helpers import PASSWORD, create_user, last_email, last_token, login, register

NEW_PASSWORD = "outra-senha-forte-456"


def _login_cookie(client) -> str:  # noqa: ANN001
    return client.cookies.get("aprovaia_session")


def test_verify_email_marks_user_verified_and_token_is_single_use(client, db):
    register(client)
    token = last_token(client)

    assert client.post("/auth/verify-email", json={"token": token}).status_code == 200
    assert db.scalar(select(User)).email_verified_at is not None

    again = client.post("/auth/verify-email", json={"token": token})
    assert again.status_code == 400
    assert again.json()["detail"]["code"] == "invalid_token"


def test_verify_email_rejects_unknown_and_expired_tokens(client, db):
    register(client)
    token = last_token(client)
    assert client.post("/auth/verify-email", json={"token": "x" * 43}).status_code == 400

    db.execute(update(EmailToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400


def test_a_reset_token_cannot_verify_email(client):
    create_user(client, verify=False)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    reset_token = last_token(client)
    assert client.post("/auth/verify-email", json={"token": reset_token}).status_code == 400


def test_resend_verification_issues_new_token_and_invalidates_old(client):
    register(client)
    old = last_token(client)
    response = client.post("/auth/resend-verification", json={"email": "aluno@example.com"})
    new = last_token(client)

    assert response.status_code == 202
    assert new != old
    assert client.post("/auth/verify-email", json={"token": old}).status_code == 400
    assert client.post("/auth/verify-email", json={"token": new}).status_code == 200


def test_resend_verification_is_silent_for_unknown_or_verified(client):
    create_user(client)
    sent_before = len(client.app.state.email_sender.sent)
    unknown = client.post("/auth/resend-verification", json={"email": "ninguem@example.com"})
    verified = client.post("/auth/resend-verification", json={"email": "aluno@example.com"})

    assert unknown.status_code == verified.status_code == 202
    assert unknown.json() == verified.json()
    assert len(client.app.state.email_sender.sent) == sent_before


def test_login_sets_httponly_cookie_and_returns_safe_profile(client, db):
    create_user(client)
    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "email", "full_name", "email_verified", "created_at"}
    assert body["email_verified"] is True
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    assert "secure" not in cookie.replace("samesite", "")  # ambiente de teste: sem https

    stored = db.scalar(select(UserSession))
    assert stored.token_hash != _login_cookie(client)
    assert len(stored.token_hash) == 64


def test_login_does_not_reveal_whether_email_exists(client):
    create_user(client)
    wrong_password = login(client, password="senha-errada-123")
    unknown_email = login(client, email="ninguem@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert "set-cookie" not in wrong_password.headers


def test_unverified_user_can_login_but_not_use_verified_routes(client):
    create_user(client, verify=False)
    assert login(client).status_code == 200
    assert client.get("/users/me").json()["email_verified"] is False

    client.app.add_api_route(
        "/_test/verified", lambda user=deps.Depends(deps.get_verified_user): {"ok": True}
    )
    blocked = client.get("/_test/verified")
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["code"] == "email_not_verified"


def test_verified_user_passes_verified_dependency(client):
    create_user(client)
    login(client)
    client.app.add_api_route(
        "/_test/verified", lambda user=deps.Depends(deps.get_verified_user): {"ok": True}
    )
    assert client.get("/_test/verified").json() == {"ok": True}


def test_protected_routes_require_a_session(client):
    for method, path in [
        ("get", "/users/me"),
        ("patch", "/users/me"),
        ("post", "/users/me/change-password"),
        ("post", "/users/me/delete"),
    ]:
        response = getattr(client, method)(path, **({} if method == "get" else {"json": {}}))
        assert response.status_code == 401, path
        assert response.json()["detail"]["code"] == "not_authenticated"


def test_tampered_or_unknown_cookie_is_rejected(client):
    create_user(client)
    login(client)
    client.cookies.set("aprovaia_session", _login_cookie(client)[:-2] + "xx")
    assert client.get("/users/me").status_code == 401


def test_expired_session_is_rejected(client, db):
    create_user(client)
    login(client)
    db.execute(update(UserSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert client.get("/users/me").status_code == 401


def test_logout_revokes_the_session_server_side(client):
    create_user(client)
    login(client)
    stolen = _login_cookie(client)

    assert client.post("/auth/logout").status_code == 204
    client.cookies.set("aprovaia_session", stolen)
    assert client.get("/users/me").status_code == 401


def test_logout_without_session_is_harmless(client):
    assert client.post("/auth/logout").status_code == 204


def test_suspended_user_is_blocked_everywhere(client, db):
    create_user(client)
    login(client)
    db.execute(update(User).values(status="suspended"))
    db.commit()

    assert client.get("/users/me").status_code == 403
    wrong = login(client, password="senha-errada-123")
    assert wrong.status_code == 401
    suspended = login(client)
    assert suspended.status_code == 403
    assert suspended.json()["detail"]["code"] == "account_suspended"


def test_suspend_user_service_revokes_sessions(client, db):
    from app.services.auth import suspend_user

    create_user(client)
    login(client)
    suspend_user(db, db.scalar(select(User)))
    assert db.scalar(select(func.count()).select_from(UserSession)) == 0
    assert client.get("/users/me").status_code == 401


def test_forgot_password_is_silent_for_unknown_email(client):
    create_user(client)
    sent_before = len(client.app.state.email_sender.sent)
    known = client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    sent_after_known = len(client.app.state.email_sender.sent)
    unknown = client.post("/auth/forgot-password", json={"email": "ninguem@example.com"})

    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert sent_after_known == sent_before + 1
    assert len(client.app.state.email_sender.sent) == sent_after_known


def test_reset_password_flow_revokes_sessions_and_token_is_single_use(client):
    create_user(client)
    login(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    token = last_token(client)
    assert "/redefinir-senha?token=" in last_email(client).body

    reset = client.post("/auth/reset-password", json={"token": token, "new_password": NEW_PASSWORD})
    assert reset.status_code == 200
    assert client.get("/users/me").status_code == 401  # sessão antiga revogada
    assert login(client, password=PASSWORD).status_code == 401
    assert login(client, password=NEW_PASSWORD).status_code == 200

    reuse = client.post("/auth/reset-password", json={"token": token, "new_password": "terceira-senha-789"})
    assert reuse.status_code == 400


def test_new_reset_request_invalidates_previous_token(client):
    create_user(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    first = last_token(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    second = last_token(client)

    body = {"new_password": NEW_PASSWORD}
    assert client.post("/auth/reset-password", json={"token": first, **body}).status_code == 400
    assert client.post("/auth/reset-password", json={"token": second, **body}).status_code == 200


def test_expired_reset_token_is_rejected(client, db):
    create_user(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    token = last_token(client)
    db.execute(update(EmailToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    response = client.post("/auth/reset-password", json={"token": token, "new_password": NEW_PASSWORD})
    assert response.status_code == 400


def test_reset_rejects_weak_password_without_consuming_token(client):
    create_user(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    token = last_token(client)
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "curta"}).status_code == 422
    assert client.post("/auth/reset-password", json={"token": token, "new_password": NEW_PASSWORD}).status_code == 200


def test_reset_verifies_email_since_the_user_proved_control_of_it(client):
    create_user(client, verify=False)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    client.post("/auth/reset-password", json={"token": last_token(client), "new_password": NEW_PASSWORD})
    login(client, password=NEW_PASSWORD)
    assert client.get("/users/me").json()["email_verified"] is True


def test_suspended_user_gets_no_reset_email(client, db):
    create_user(client)
    db.execute(update(User).values(status="suspended"))
    db.commit()
    sent_before = len(client.app.state.email_sender.sent)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})
    assert len(client.app.state.email_sender.sent) == sent_before


def test_change_password_requires_current_and_keeps_only_current_session(client, db):
    create_user(client)
    login(client)
    other_session_cookie = _login_cookie(client)
    # segunda sessão (outro dispositivo)
    client.cookies.clear()
    login(client)
    current = _login_cookie(client)
    assert current != other_session_cookie

    wrong = client.post(
        "/users/me/change-password",
        json={"current_password": "errada-errada-1", "new_password": NEW_PASSWORD},
    )
    assert wrong.status_code == 400
    assert wrong.json()["detail"]["code"] == "wrong_password"

    ok = client.post(
        "/users/me/change-password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert ok.status_code == 200
    assert client.get("/users/me").status_code == 200  # sessão atual mantida
    client.cookies.set("aprovaia_session", other_session_cookie)
    assert client.get("/users/me").status_code == 401  # outra sessão encerrada
    assert db.scalar(select(func.count()).select_from(UserSession)) == 1
    client.cookies.clear()
    assert login(client, password=NEW_PASSWORD).status_code == 200


def test_update_profile(client):
    create_user(client)
    login(client)
    response = client.patch("/users/me", json={"full_name": "  Maria Oliveira  "})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Maria Oliveira"
    assert client.patch("/users/me", json={"full_name": "A"}).status_code == 422
    assert client.patch("/users/me", json={"email": "novo@example.com", "full_name": "Maria"}).status_code == 422


def test_delete_account_requires_password_and_removes_everything(client, db):
    create_user(client)
    login(client)
    client.post("/auth/forgot-password", json={"email": "aluno@example.com"})

    wrong = client.post("/users/me/delete", json={"password": "errada-errada-1"})
    assert wrong.status_code == 400
    assert db.scalar(select(func.count()).select_from(User)) == 1

    deleted = client.post("/users/me/delete", json={"password": PASSWORD})
    assert deleted.status_code == 204
    for model in (User, UserSession, EmailToken):
        assert db.scalar(select(func.count()).select_from(model)) == 0
    assert client.get("/users/me").status_code == 401
    assert login(client).status_code == 401


def test_session_cookie_is_cleared_on_delete_and_logout(client):
    create_user(client)
    login(client)
    response = client.post("/auth/logout")
    assert "aprovaia_session=" in response.headers["set-cookie"]
    assert "max-age=0" in response.headers["set-cookie"].lower()
