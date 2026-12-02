from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import (
    burn_password_verification,
    generate_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)
from app.models import AgeRefusalCounter, EmailToken, User, UserSession
from app.models.email_token import RESET_PASSWORD, VERIFY_EMAIL
from app.schemas.auth import RegisterRequest

MIN_AGE = 18
VERIFY_TOKEN_TTL = timedelta(hours=24)
RESET_TOKEN_TTL = timedelta(hours=1)


def _invalid_token() -> ApiError:
    return ApiError(400, "invalid_token", "Link inválido ou expirado.")


def brazil_today() -> date:
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def calculate_age(birth_date: date, today: date) -> int:
    before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
    return today.year - birth_date.year - int(before_birthday)


def _now() -> datetime:
    return datetime.now(UTC)


def _record_age_refusal(db: Session, day: date) -> None:
    for _ in range(2):
        updated = db.execute(
            update(AgeRefusalCounter)
            .where(AgeRefusalCounter.day == day)
            .values(count=AgeRefusalCounter.count + 1)
        )
        if updated.rowcount:
            db.commit()
            return
        try:
            db.add(AgeRefusalCounter(day=day, count=1))
            db.commit()
            return
        except IntegrityError:
            db.rollback()


def _issue_token(db: Session, user: User, purpose: str, ttl: timedelta) -> str:
    db.execute(
        delete(EmailToken).where(
            EmailToken.user_id == user.id,
            EmailToken.purpose == purpose,
            EmailToken.used_at.is_(None),
        )
    )
    raw, hashed = generate_token()
    db.add(
        EmailToken(
            user_id=user.id, purpose=purpose, token_hash=hashed, expires_at=_now() + ttl
        )
    )
    return raw


def _consume_token(db: Session, raw_token: str, purpose: str) -> EmailToken | None:
    """Marca o token como usado de forma atômica; só um chamador concorrente vence."""
    token = db.scalar(
        select(EmailToken).where(
            EmailToken.token_hash == hash_token(raw_token), EmailToken.purpose == purpose
        )
    )
    if token is None or token.expires_at <= _now():
        return None
    claimed = db.execute(
        update(EmailToken)
        .where(EmailToken.id == token.id, EmailToken.used_at.is_(None))
        .values(used_at=_now())
    )
    return token if claimed.rowcount == 1 else None


def _revoke_sessions(db: Session, user_id: str, keep_token_hash: str | None = None) -> None:
    statement = delete(UserSession).where(UserSession.user_id == user_id)
    if keep_token_hash is not None:
        statement = statement.where(UserSession.token_hash != keep_token_hash)
    db.execute(statement)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


@dataclass
class RegistrationOutcome:
    user: User
    created: bool
    verification_token: str | None = None


def register(
    db: Session, settings: Settings, payload: RegisterRequest, today: date | None = None
) -> RegistrationOutcome:
    today = today or brazil_today()
    if payload.birth_date > today:
        raise ApiError(422, "invalid_birth_date", "Data de nascimento inválida.")
    if calculate_age(payload.birth_date, today) < MIN_AGE:
        _record_age_refusal(db, today)
        raise ApiError(
            400, "underage", "Este cadastro é permitido somente para maiores de 18 anos."
        )

    password_hash = hash_password(payload.password)
    existing = get_user_by_email(db, payload.email)
    if existing is not None:
        return RegistrationOutcome(user=existing, created=False)

    user = User(
        email=payload.email,
        password_hash=password_hash,
        full_name=payload.full_name,
        birth_date=payload.birth_date,
        terms_version=settings.terms_version,
        privacy_version=settings.privacy_version,
        terms_accepted_at=_now(),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = get_user_by_email(db, payload.email)
        if existing is None:
            raise
        return RegistrationOutcome(user=existing, created=False)
    token = _issue_token(db, user, VERIFY_EMAIL, VERIFY_TOKEN_TTL)
    db.commit()
    return RegistrationOutcome(user=user, created=True, verification_token=token)


def verify_email(db: Session, raw_token: str) -> None:
    token = _consume_token(db, raw_token, VERIFY_EMAIL)
    if token is None:
        raise _invalid_token()
    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise _invalid_token()
    if user.email_verified_at is None:
        user.email_verified_at = _now()
    db.commit()


def request_verification(db: Session, email: str) -> tuple[User, str] | None:
    user = get_user_by_email(db, email)
    if user is None or not user.is_active or user.email_verified_at is not None:
        return None
    token = _issue_token(db, user, VERIFY_EMAIL, VERIFY_TOKEN_TTL)
    db.commit()
    return user, token


def login(db: Session, settings: Settings, email: str, password: str) -> tuple[User, str]:
    user = get_user_by_email(db, email)
    if user is None:
        burn_password_verification(password)
        raise ApiError(401, "invalid_credentials", "E-mail ou senha incorretos.")
    if not verify_password(user.password_hash, password):
        raise ApiError(401, "invalid_credentials", "E-mail ou senha incorretos.")
    if not user.is_active:
        raise ApiError(403, "account_suspended", "Conta suspensa. Entre em contato pelo canal de ajuda.")

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    db.execute(
        delete(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= _now())
    )
    raw, hashed = generate_token()
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hashed,
            expires_at=_now() + timedelta(days=settings.session_ttl_days),
        )
    )
    db.commit()
    return user, raw


def authenticate_session(db: Session, raw_token: str) -> User | None:
    row = db.execute(
        select(User, UserSession)
        .join(UserSession, UserSession.user_id == User.id)
        .where(UserSession.token_hash == hash_token(raw_token))
    ).first()
    if row is None:
        return None
    user, session = row
    if session.expires_at <= _now():
        return None
    return user


def logout(db: Session, raw_token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(raw_token)))
    db.commit()


def request_password_reset(db: Session, email: str) -> tuple[User, str] | None:
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return None
    token = _issue_token(db, user, RESET_PASSWORD, RESET_TOKEN_TTL)
    db.commit()
    return user, token


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    token = _consume_token(db, raw_token, RESET_PASSWORD)
    if token is None:
        raise _invalid_token()
    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise _invalid_token()
    user.password_hash = hash_password(new_password)
    if user.email_verified_at is None:
        user.email_verified_at = _now()
    _revoke_sessions(db, user.id)
    db.commit()


def change_password(
    db: Session, user: User, current_password: str, new_password: str, keep_token: str
) -> None:
    if not verify_password(user.password_hash, current_password):
        raise ApiError(400, "wrong_password", "Senha atual incorreta.")
    user.password_hash = hash_password(new_password)
    _revoke_sessions(db, user.id, keep_token_hash=hash_token(keep_token))
    db.commit()


def update_profile(db: Session, user: User, full_name: str) -> User:
    user.full_name = full_name
    db.commit()
    return user


def delete_account(db: Session, user: User, password: str) -> None:
    if not verify_password(user.password_hash, password):
        raise ApiError(400, "wrong_password", "Senha incorreta.")
    db.delete(user)
    db.commit()


def suspend_user(db: Session, user: User) -> None:
    user.status = "suspended"
    _revoke_sessions(db, user.id)
    db.commit()
