from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api import deps
from app.api.routes.auth import user_response
from app.core.config import Settings
from app.core.rate_limit import RateLimits
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    MessageResponse,
    UpdateProfileRequest,
    UserResponse,
)
from app.services import auth as auth_service

router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(deps.enforce_trusted_origin)],
)


@router.get("/me", response_model=UserResponse)
def read_me(user: User = Depends(deps.get_current_user)) -> UserResponse:
    return user_response(user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UpdateProfileRequest,
    user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    return user_response(auth_service.update_profile(db, user, payload.full_name))


@router.post("/me/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(deps.get_current_user),
    token: str | None = Depends(deps.get_session_token),
    db: Session = Depends(get_db),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> MessageResponse:
    limits.enforce(limits.password_check_by_user, user.id)
    assert token is not None
    auth_service.change_password(db, user, payload.current_password, payload.new_password, token)
    return MessageResponse(message="Senha alterada. Outras sessões foram encerradas.")


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(
    payload: DeleteAccountRequest,
    response: Response,
    user: User = Depends(deps.get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(deps.get_settings_dep),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> None:
    limits.enforce(limits.password_check_by_user, user.id)
    auth_service.delete_account(db, user, payload.password)
    deps.clear_session_cookie(response, settings)
