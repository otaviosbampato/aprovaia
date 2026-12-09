from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)


def _normalize_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254:
        raise ValueError("e-mail muito longo")
    return value


Email = Annotated[EmailStr, AfterValidator(_normalize_email)]
Password = Annotated[str, Field(min_length=10, max_length=128)]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
RawToken = Annotated[str, Field(min_length=20, max_length=200)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(StrictModel):
    email: Email
    password: Password
    full_name: FullName
    birth_date: date
    accept_terms: Literal[True]
    declare_adult: Literal[True]

    @model_validator(mode="after")
    def password_must_not_be_email(self) -> "RegisterRequest":
        if self.password.lower() == str(self.email):
            raise ValueError("a senha não pode ser igual ao e-mail")
        return self


class LoginRequest(StrictModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class EmailRequest(StrictModel):
    email: Email


class TokenRequest(StrictModel):
    token: RawToken


class ResetPasswordRequest(StrictModel):
    token: RawToken
    new_password: Password


class ChangePasswordRequest(StrictModel):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password


class UpdateProfileRequest(StrictModel):
    full_name: FullName


class DeleteAccountRequest(StrictModel):
    password: Annotated[str, Field(min_length=1, max_length=128)]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    email_verified: bool
    created_at: datetime


class MessageResponse(BaseModel):
    message: str
