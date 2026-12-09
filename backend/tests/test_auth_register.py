from datetime import timedelta

from sqlalchemy import func, select

from app.core.security import verify_password
from app.models import AgeRefusalCounter, EmailToken, User
from app.services.auth import brazil_today
from tests.helpers import PASSWORD, last_email, register, register_payload, years_ago


def test_register_creates_unverified_user_and_sends_verification(client, db):
    response = register(client)

    assert response.status_code == 202
    assert "session" not in response.headers.get("set-cookie", "")
    user = db.scalar(select(User))
    assert user.email == "aluno@example.com"
    assert user.email_verified_at is None
    assert user.status == "active"
    assert user.terms_version == "1.0" and user.privacy_version == "1.0"
    assert last_email(client).to == "aluno@example.com"
    assert "/verificar-email?token=" in last_email(client).body


def test_password_is_hashed_with_argon2(client, db):
    register(client)
    user = db.scalar(select(User))
    assert user.password_hash.startswith("$argon2")
    assert PASSWORD not in user.password_hash
    assert verify_password(user.password_hash, PASSWORD)


def test_email_is_normalized(client, db):
    register(client, "  Aluno@Example.COM ")
    assert db.scalar(select(User)).email == "aluno@example.com"


def test_verification_token_is_stored_hashed(client, db):
    register(client)
    raw = last_email(client).body.split("token=")[1].split()[0]
    stored = db.scalar(select(EmailToken))
    assert stored.token_hash != raw
    assert raw not in stored.token_hash


def test_duplicate_email_is_indistinguishable_and_creates_nothing(client, db):
    first = register(client)
    second = register(client, full_name="Outra Pessoa")

    assert (second.status_code, second.json()) == (first.status_code, first.json())
    assert db.scalar(select(func.count()).select_from(User)) == 1
    assert db.scalar(select(User)).full_name == "Maria Souza"
    assert "já está cadastrado" in last_email(client).body
    assert "token=" not in last_email(client).body


def test_underage_is_refused_without_storing_anything(client, db):
    response = register(client, birth_date=years_ago(17).isoformat())

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "underage",
        "message": "Este cadastro é permitido somente para maiores de 18 anos.",
    }
    assert db.scalar(select(func.count()).select_from(User)) == 0
    assert db.scalar(select(func.count()).select_from(EmailToken)) == 0
    assert len(client.app.state.email_sender.sent) == 0


def test_underage_refusal_only_increments_aggregate_counter(client, db):
    register(client, "a@example.com", birth_date=years_ago(16).isoformat())
    register(client, "b@example.com", birth_date=years_ago(10).isoformat())

    counter = db.scalar(select(AgeRefusalCounter))
    assert counter.day == brazil_today()
    assert counter.count == 2
    assert {c.name for c in AgeRefusalCounter.__table__.columns} == {"day", "count"}


def test_turning_18_today_is_allowed(client):
    assert register(client, birth_date=years_ago(18).isoformat()).status_code == 202


def test_turning_18_tomorrow_is_refused(client):
    birth = years_ago(18) + timedelta(days=1)
    assert register(client, birth_date=birth.isoformat()).status_code == 400


def test_future_birth_date_is_rejected(client, db):
    birth = brazil_today() + timedelta(days=1)
    response = register(client, birth_date=birth.isoformat())
    assert response.status_code == 422
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_age_is_validated_by_the_server_not_a_client_flag(client):
    response = register(client, birth_date=years_ago(15).isoformat(), declare_adult=True)
    assert response.status_code == 400


def test_terms_and_adult_declaration_are_required(client):
    assert register(client, accept_terms=False).status_code == 422
    assert register(client, declare_adult=False).status_code == 422
    payload = register_payload()
    del payload["accept_terms"]
    assert client.post("/auth/register", json=payload).status_code == 422


def test_short_password_and_password_equal_to_email_are_rejected(client):
    assert register(client, password="curta123").status_code == 422
    assert register(client, "alunoalunoaluno@example.com", password="alunoalunoaluno@example.com").status_code == 422


def test_invalid_email_and_unknown_fields_are_rejected(client):
    assert register(client, "nao-e-email").status_code == 422
    assert register(client, role="admin").status_code == 422
