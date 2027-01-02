import re

from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Mật khẩu phải có ít nhất 8 ký tự")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Mật khẩu phải có ít nhất một chữ hoa")
    if not re.search(r"[0-9]", password):
        raise ValueError("Mật khẩu phải có ít nhất một chữ số")
    return password


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def password_rules(cls, value: str) -> str:
        return validate_password(value)


class ResendVerificationRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def password_rules(cls, value: str) -> str:
        return validate_password(value)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class OAuthExchangeRequest(BaseModel):
    code: str = Field(min_length=1)
    redirect_uri: str | None = None


class OAuthLinkRequest(BaseModel):
    provider: str = Field(min_length=2, max_length=20)
    email: EmailStr
    password: str
    link_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")
    new_password: str
    confirm_password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("new_password")
    @classmethod
    def password_rules(cls, value: str) -> str:
        return validate_password(value)

    @field_validator("confirm_password")
    @classmethod
    def password_confirmation(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Mật khẩu xác nhận phải có ít nhất 8 ký tự")
        return value
