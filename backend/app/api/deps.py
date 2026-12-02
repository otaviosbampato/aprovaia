from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.rate_limit import RateLimits
from app.db.session import get_db
from app.models import User
from app.services import auth as auth_service

_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_rate_limits(request: Request) -> RateLimits:
    return request.app.state.rate_limits


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def enforce_trusted_origin(request: Request) -> None:
    """Defesa contra CSRF: requisições que alteram estado só vêm das origens do frontend."""
    if request.method not in _UNSAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin is None or origin not in request.app.state.settings.cors_origins:
        raise ApiError(403, "untrusted_origin", "Origem da requisição não permitida.")


def get_session_token(request: Request) -> str | None:
    return request.cookies.get(request.app.state.settings.session_cookie_name)


def get_current_user(
    token: str | None = Depends(get_session_token), db: Session = Depends(get_db)
) -> User:
    if not token:
        raise ApiError(401, "not_authenticated", "Faça login para continuar.")
    user = auth_service.authenticate_session(db, token)
    if user is None:
        raise ApiError(401, "not_authenticated", "Sessão expirada. Faça login novamente.")
    if not user.is_active:
        raise ApiError(403, "account_suspended", "Conta suspensa. Entre em contato pelo canal de ajuda.")
    return user


def get_verified_user(user: User = Depends(get_current_user)) -> User:
    if user.email_verified_at is None:
        raise ApiError(403, "email_not_verified", "Confirme seu e-mail para usar este recurso.")
    return user


def set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_days * 24 * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.session_cookie_samesite,
        domain=settings.session_cookie_domain,
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.session_cookie_samesite,
        domain=settings.session_cookie_domain,
        path="/",
    )
