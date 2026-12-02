from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import Settings
from app.core.rate_limit import RateLimits
from app.db.session import get_db
from app.schemas.auth import (
    EmailRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenRequest,
    UserResponse,
)
from app.services import auth as auth_service
from app.services import email as email_service

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    dependencies=[Depends(deps.enforce_trusted_origin)],
)

GENERIC_EMAIL_MESSAGE = (
    "Se o e-mail informado puder receber a mensagem, enviaremos as instruções em instantes."
)


def user_response(user) -> UserResponse:  # noqa: ANN001
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        email_verified=user.email_verified_at is not None,
        created_at=user.created_at,
    )


def _queue_email(request: Request, background: BackgroundTasks, message) -> None:  # noqa: ANN001
    background.add_task(email_service.deliver, request.app.state.email_sender, message)


@router.post("/register", status_code=status.HTTP_202_ACCEPTED, response_model=MessageResponse)
def register(
    payload: RegisterRequest,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> MessageResponse:
    limits.enforce(limits.register_by_ip, deps.client_ip(request))
    outcome = auth_service.register(db, settings, payload)
    if outcome.created and outcome.verification_token:
        message = email_service.verification_email(
            settings, outcome.user.email, outcome.user.full_name, outcome.verification_token
        )
    else:
        message = email_service.already_registered_email(
            settings, outcome.user.email, outcome.user.full_name
        )
    _queue_email(request, background, message)
    return MessageResponse(message=GENERIC_EMAIL_MESSAGE)


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(payload: TokenRequest, db: Session = Depends(get_db)) -> MessageResponse:
    auth_service.verify_email(db, payload.token)
    return MessageResponse(message="E-mail confirmado com sucesso.")


@router.post(
    "/resend-verification", status_code=status.HTTP_202_ACCEPTED, response_model=MessageResponse
)
def resend_verification(
    payload: EmailRequest,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> MessageResponse:
    limits.enforce(limits.email_by_ip, deps.client_ip(request))
    limits.enforce(limits.email_by_address, payload.email)
    issued = auth_service.request_verification(db, payload.email)
    if issued is not None:
        user, token = issued
        _queue_email(
            request, background, email_service.verification_email(settings, user.email, user.full_name, token)
        )
    return MessageResponse(message=GENERIC_EMAIL_MESSAGE)


@router.post("/login", response_model=UserResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> UserResponse:
    limits.enforce(limits.login_by_ip, deps.client_ip(request))
    limits.enforce(limits.login_by_email, payload.email)
    user, token = auth_service.login(db, settings, payload.email, payload.password)
    deps.set_session_cookie(response, settings, token)
    return user_response(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Depends(deps.get_session_token),
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
) -> None:
    if token:
        auth_service.logout(db, token)
    deps.clear_session_cookie(response, settings)


@router.post(
    "/forgot-password", status_code=status.HTTP_202_ACCEPTED, response_model=MessageResponse
)
def forgot_password(
    payload: EmailRequest,
    request: Request,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> MessageResponse:
    limits.enforce(limits.email_by_ip, deps.client_ip(request))
    limits.enforce(limits.email_by_address, payload.email)
    issued = auth_service.request_password_reset(db, payload.email)
    if issued is not None:
        user, token = issued
        _queue_email(
            request, background, email_service.password_reset_email(settings, user.email, user.full_name, token)
        )
    return MessageResponse(message=GENERIC_EMAIL_MESSAGE)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest, db: Session = Depends(get_db)
) -> MessageResponse:
    auth_service.reset_password(db, payload.token, payload.new_password)
    return MessageResponse(message="Senha redefinida. Entre com a nova senha.")
