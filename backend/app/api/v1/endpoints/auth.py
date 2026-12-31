import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, ResendVerificationRequest
from app.services.mail_service import send_verification_email

router = APIRouter(prefix="/auth", tags=["Authentication"])
TOKEN_LIFETIME_MINUTES = 15


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode("ascii"))


def _signing_key() -> bytes:
    secret = (getattr(settings, "JWT_SECRET_KEY", "") or "").strip()
    if not secret:
        if getattr(settings, "DEBUG", False):
            secret = "dev-only-insecure-secret-change-me"
        else:
            raise HTTPException(
                status_code=500,
                detail="Thiếu JWT_SECRET_KEY trong cấu hình máy chủ",
            )
    return secret.encode("utf-8")


def sign_pending_token(payload: dict) -> str:
    body = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    )
    sig = hmac.new(_signing_key(), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64url_encode(sig)}"


def verify_pending_token(token: str) -> dict:
    parts = token.split(".")
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Liên kết xác thực không hợp lệ")

    body, sig_b64 = parts
    expected_sig = hmac.new(_signing_key(), body.encode("ascii"), hashlib.sha256).digest()

    try:
        actual_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Liên kết xác thực không hợp lệ") from exc

    if not hmac.compare_digest(expected_sig, actual_sig):
        raise HTTPException(status_code=400, detail="Liên kết xác thực không hợp lệ")

    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or datetime.now(timezone.utc).timestamp() >= exp:
        raise HTTPException(status_code=400, detail="Liên kết xác thực đã hết hạn")

    for field in ("full_name", "email", "password_hash"):
        if not payload.get(field):
            raise HTTPException(status_code=400, detail="Dữ liệu liên kết không hợp lệ")

    return payload


def _send_registration_email(full_name: str, email: str, password: str) -> None:
    normalized_email = email.strip().lower()
    clean_name = full_name.strip()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_LIFETIME_MINUTES)

    token = sign_pending_token(
        {
            "full_name": clean_name,
            "email": normalized_email,
            "password_hash": hash_password(password),
            "jti": secrets.token_hex(8),
            "exp": expires_at.timestamp(),
        }
    )

    try:
        send_verification_email(normalized_email, clean_name, token)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Không thể gửi email xác thực. Vui lòng thử lại. ({type(exc).__name__})",
        ) from exc


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Email đã được đăng ký")

    _send_registration_email(payload.full_name, email, payload.password)
    return {
        "message": "Đã gửi thư xác minh. Tài khoản sẽ được tạo sau khi bạn nhấp vào liên kết.",
        "email": email,
        "expires_in_minutes": TOKEN_LIFETIME_MINUTES,
        "is_verified": False,
    }


@router.get("/verify-email")
def verify_email(token: str = Query(..., min_length=20), db: Session = Depends(get_db)):
    data = verify_pending_token(token)
    email = str(data["email"]).strip().lower()

    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Email đã được đăng ký trước đó")

    now = datetime.now(timezone.utc)
    user = User(
        user_code=f"USR{secrets.token_hex(6).upper()}",
        full_name=str(data["full_name"]).strip(),
        email=email,
        password_hash=str(data["password_hash"]),
        account_status="ACTIVE",
        is_verified=True,
        verified_at=now,
        email_verified_at=now,
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email đã được đăng ký trước đó") from exc

    return {
        "message": "Xác minh thành công. Tài khoản đã được tạo.",
        "email": user.email,
        "is_verified": True,
    }


@router.post("/resend-verification")
def resend_verification(payload: ResendVerificationRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Tài khoản đã tồn tại và không cần xác minh lại")

    _send_registration_email(payload.full_name, email, payload.password)
    return {
        "message": "Đã gửi lại thư xác minh. Tài khoản sẽ được tạo sau khi bạn xác nhận.",
        "email": email,
        "expires_in_minutes": TOKEN_LIFETIME_MINUTES,
    }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )
    if user.account_status == "LOCKED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản của bạn đã bị khóa",
        )
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản chưa xác thực email",
        )

    access_token = create_access_token(user)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "is_verified": user.is_verified,
        },
    }


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    return {"message": "Đăng xuất thành công"}