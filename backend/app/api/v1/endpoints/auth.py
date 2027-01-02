import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.oauth_account import OAuthAccount
from app.models.password_reset_otp import PasswordResetOTP
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    OAuthExchangeRequest,
    OAuthLinkRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.services.mail_service import send_password_reset_otp, send_verification_email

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
    expected_sig = hmac.new(
        _signing_key(), body.encode("ascii"), hashlib.sha256
    ).digest()

    try:
        actual_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail="Liên kết xác thực không hợp lệ"
        ) from exc

    if not hmac.compare_digest(expected_sig, actual_sig):
        raise HTTPException(status_code=400, detail="Liên kết xác thực không hợp lệ")

    exp = payload.get("exp")
    if (
        not isinstance(exp, (int, float))
        or datetime.now(timezone.utc).timestamp() >= exp
    ):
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


class UpdateProfileRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)


@router.patch("/me")
def update_me(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clean_name = payload.full_name.strip()
    if len(clean_name) < 2:
        raise HTTPException(status_code=400, detail="Họ tên phải có ít nhất 2 ký tự")

    current_user.full_name = clean_name
    db.commit()
    db.refresh(current_user)
    return _user_payload(current_user)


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
        raise HTTPException(
            status_code=409, detail="Email đã được đăng ký trước đó"
        ) from exc

    return {
        "message": "Xác minh thành công. Tài khoản đã được tạo.",
        "email": user.email,
        "is_verified": True,
    }


@router.post("/resend-verification")
def resend_verification(
    payload: ResendVerificationRequest, db: Session = Depends(get_db)
):
    email = str(payload.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(
            status_code=409, detail="Tài khoản đã tồn tại và không cần xác minh lại"
        )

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
def logout(response: Response, current_user: User = Depends(get_current_user)):
    response.delete_cookie("oauth_session")
    return {"message": "Đăng xuất thành công"}


PASSWORD_RESET_OTP_MINUTES = 10
PASSWORD_RESET_MAX_ATTEMPTS = 5


def _otp_hash(otp: str) -> str:
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))

    if user:
        now = datetime.now(timezone.utc)
        active_otps = db.scalars(
            select(PasswordResetOTP).where(
                PasswordResetOTP.user_id == user.id,
                PasswordResetOTP.used_at.is_(None),
            )
        ).all()
        for active in active_otps:
            active.used_at = now

        otp = f"{secrets.randbelow(1_000_000):06d}"
        expires_at = now + timedelta(minutes=PASSWORD_RESET_OTP_MINUTES)
        db.add(
            PasswordResetOTP(
                user_id=user.id,
                otp_hash=_otp_hash(otp),
                expires_at=expires_at,
                attempts=0,
            )
        )
        db.commit()

        try:
            send_password_reset_otp(email, user.full_name, otp)
        except Exception:
            # Không tiết lộ trạng thái tài khoản hoặc lỗi SMTP cho phía client.
            pass

    return {
        "message": "Nếu email tồn tại trong hệ thống, mã OTP đặt lại mật khẩu đã được gửi.",
        "expires_in_minutes": PASSWORD_RESET_OTP_MINUTES,
    }


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    if payload.new_password != payload.confirm_password:
        raise HTTPException(
            status_code=400,
            detail="Mật khẩu xác nhận không khớp",
        )

    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(
            status_code=400,
            detail="OTP không hợp lệ hoặc đã hết hạn",
        )

    record = db.scalar(
        select(PasswordResetOTP)
        .where(
            PasswordResetOTP.user_id == user.id,
            PasswordResetOTP.used_at.is_(None),
        )
        .order_by(desc(PasswordResetOTP.created_at))
        .limit(1)
    )
    now = datetime.now(timezone.utc)

    if (
        not record
        or record.expires_at <= now
        or record.attempts >= PASSWORD_RESET_MAX_ATTEMPTS
    ):
        if record:
            record.used_at = now
            db.commit()
        raise HTTPException(
            status_code=400,
            detail="OTP không hợp lệ, đã hết hạn hoặc đã đạt giới hạn thử",
        )

    if not secrets.compare_digest(record.otp_hash, _otp_hash(payload.otp)):
        record.attempts += 1
        if record.attempts >= PASSWORD_RESET_MAX_ATTEMPTS:
            record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Mã OTP không đúng",
        )

    user.password_hash = hash_password(payload.new_password)
    record.used_at = now

    all_unused = db.scalars(
        select(PasswordResetOTP).where(
            PasswordResetOTP.user_id == user.id,
            PasswordResetOTP.used_at.is_(None),
        )
    ).all()
    for unused in all_unused:
        unused.used_at = now

    db.commit()
    return {"message": "Cập nhật mật khẩu thành công"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "role": current_user.role,
        "is_verified": current_user.is_verified,
    }


def _check_provider(provider: str) -> str:
    provider = provider.lower()
    if provider not in ("google", "facebook"):
        raise HTTPException(
            status_code=404, detail="Nhà cung cấp OAuth không được hỗ trợ"
        )
    return provider


def _sign_oauth_payload(payload: dict, ttl_minutes: int = 10) -> str:
    data = dict(payload)
    data["exp"] = (
        datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
    ).timestamp()
    data["jti"] = secrets.token_hex(16)
    return sign_pending_token(data)


def _verify_oauth_payload(token: str, expected_type: str) -> dict:
    parts = token.split(".")
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="OAuth token không hợp lệ")

    body, sig_b64 = parts
    expected_sig = hmac.new(
        _signing_key(), body.encode("ascii"), hashlib.sha256
    ).digest()
    try:
        actual_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="OAuth token không hợp lệ") from exc

    if not hmac.compare_digest(expected_sig, actual_sig):
        raise HTTPException(status_code=400, detail="OAuth token không hợp lệ")
    if payload.get("typ") != expected_type:
        raise HTTPException(status_code=400, detail="OAuth token không đúng loại")
    exp = payload.get("exp")
    if (
        not isinstance(exp, (int, float))
        or datetime.now(timezone.utc).timestamp() >= exp
    ):
        raise HTTPException(status_code=400, detail="OAuth token đã hết hạn")
    return payload


def _oauth_redirect_uri(provider: str, request: Request) -> str:
    configured = getattr(settings, f"{provider.upper()}_REDIRECT_URI", "")
    if configured:
        return configured
    return str(request.url_for("oauth_callback", provider=provider))


@router.get("/oauth/{provider}/login")
def oauth_login(provider: str, request: Request):
    provider = _check_provider(provider)
    redirect_uri = _oauth_redirect_uri(provider, request)
    state = _sign_oauth_payload({"typ": "oauth_state", "provider": provider})

    if provider == "google":
        if not settings.GOOGLE_CLIENT_ID:
            raise HTTPException(status_code=503, detail="Chưa cấu hình Google OAuth")
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
        return RedirectResponse(
            f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        )

    if not settings.FACEBOOK_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Chưa cấu hình Facebook OAuth")
    params = {
        "client_id": settings.FACEBOOK_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "public_profile,email",
        "state": state,
    }
    return RedirectResponse(
        f"https://www.facebook.com/v20.0/dialog/oauth?{urlencode(params)}"
    )


def _exchange_google(code: str, redirect_uri: str) -> dict:
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Chưa cấu hình Google OAuth")
    with httpx.Client(timeout=15) as client:
        token_res = client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_res.status_code != 200:
            raise HTTPException(status_code=400, detail="Không thể xác thực mã Google")
        access_token = token_res.json().get("access_token")
        profile_res = client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    if profile_res.status_code != 200:
        raise HTTPException(
            status_code=400, detail="Không thể lấy thông tin tài khoản Google"
        )
    profile = profile_res.json()
    if not profile.get("email") or profile.get("email_verified") is False:
        raise HTTPException(
            status_code=400, detail="Tài khoản Google chưa có email đã xác thực"
        )
    return {
        "provider_user_id": str(profile["sub"]),
        "email": str(profile["email"]).strip().lower(),
        "name": str(profile.get("name") or profile["email"].split("@")[0]),
    }


def _exchange_facebook(code: str, redirect_uri: str) -> dict:
    if not settings.FACEBOOK_CLIENT_ID or not settings.FACEBOOK_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Chưa cấu hình Facebook OAuth")
    with httpx.Client(timeout=15) as client:
        token_res = client.get(
            "https://graph.facebook.com/v20.0/oauth/access_token",
            params={
                "client_id": settings.FACEBOOK_CLIENT_ID,
                "client_secret": settings.FACEBOOK_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "code": code,
            },
        )
        if token_res.status_code != 200:
            raise HTTPException(
                status_code=400, detail="Không thể xác thực mã Facebook"
            )
        access_token = token_res.json().get("access_token")
        profile_res = client.get(
            "https://graph.facebook.com/me",
            params={"fields": "id,name,email", "access_token": access_token},
        )
    if profile_res.status_code != 200:
        raise HTTPException(
            status_code=400, detail="Không thể lấy thông tin tài khoản Facebook"
        )
    profile = profile_res.json()
    if not profile.get("email"):
        raise HTTPException(
            status_code=400, detail="Tài khoản Facebook không chia sẻ email"
        )
    return {
        "provider_user_id": str(profile["id"]),
        "email": str(profile["email"]).strip().lower(),
        "name": str(profile.get("name") or profile["email"].split("@")[0]),
    }


def _complete_oauth(provider: str, profile: dict, db: Session) -> dict:
    email = profile["email"]
    provider_user_id = profile["provider_user_id"]
    now = datetime.now(timezone.utc)

    oauth = db.scalar(
        select(OAuthAccount).where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_user_id == provider_user_id,
        )
    )
    if oauth:
        user = db.get(User, oauth.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")
        if user.account_status == "LOCKED":
            raise HTTPException(status_code=403, detail="Tài khoản của bạn đã bị khóa")

        provider_name = (profile.get("name") or "").strip()
        if provider_name and user.full_name != provider_name:
            user.full_name = provider_name

        if not user.is_verified:
            user.is_verified = True
            user.verified_at = now
            user.email_verified_at = now
        user.last_login_at = now
        db.commit()
        return {"access_token": create_access_token(user), "user": _user_payload(user)}

    user = db.scalar(select(User).where(User.email == email))
    if user:
        if user.account_status == "LOCKED":
            raise HTTPException(status_code=403, detail="Tài khoản của bạn đã bị khóa")

        # Chỉ tự động liên kết khi provider xác nhận email (Google đã kiểm tra email_verified ở _exchange_google)
        if provider != "google":
            link_token = _sign_oauth_payload(
                {
                    "typ": "oauth_link",
                    "provider": provider,
                    "provider_user_id": provider_user_id,
                    "email": email,
                }
            )
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "REQUIRE_PASSWORD_LINK",
                    "message": "Email đã tồn tại. Nhập mật khẩu tài khoản để xác nhận liên kết.",
                    "email": email,
                    "provider": provider,
                    "link_token": link_token,
                },
            )

        existing_link = db.scalar(
            select(OAuthAccount).where(
                OAuthAccount.provider == provider,
                OAuthAccount.user_id == user.id,
            )
        )
        if existing_link and existing_link.provider_user_id != provider_user_id:
            raise HTTPException(
                status_code=409,
                detail="Tài khoản này đã liên kết với một tài khoản Google khác",
            )

        if not existing_link:
            db.add(
                OAuthAccount(
                    user_id=user.id,
                    provider=provider,
                    provider_user_id=provider_user_id,
                    provider_email=email,
                )
            )
        if not user.is_verified:
            user.is_verified = True
            user.verified_at = now
            user.email_verified_at = now
        user.last_login_at = now

        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Tài khoản xã hội này đã được liên kết với tài khoản khác",
            ) from exc

        return {"access_token": create_access_token(user), "user": _user_payload(user)}

    new_user = User(
        user_code=f"USR{secrets.token_hex(6).upper()}",
        full_name=profile["name"],
        email=email,
        password_hash=None,
        account_status="ACTIVE",
        is_verified=True,
        verified_at=now,
        email_verified_at=now,
        last_login_at=now,
    )
    db.add(new_user)
    db.flush()
    db.add(
        OAuthAccount(
            user_id=new_user.id,
            provider=provider,
            provider_user_id=provider_user_id,
            provider_email=email,
        )
    )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Tài khoản xã hội này đã được liên kết với tài khoản khác",
        ) from exc

    return {
        "access_token": create_access_token(new_user),
        "user": _user_payload(new_user),
    }


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "is_verified": user.is_verified,
    }


@router.post("/oauth/{provider}/exchange")
def oauth_exchange(
    provider: str,
    payload: OAuthExchangeRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    provider = _check_provider(provider)
    redirect_uri = payload.redirect_uri or _oauth_redirect_uri(provider, request)
    profile = (
        _exchange_google(payload.code, redirect_uri)
        if provider == "google"
        else _exchange_facebook(payload.code, redirect_uri)
    )
    result = _complete_oauth(provider, profile, db)
    return {
        "access_token": result["access_token"],
        "token_type": "bearer",
        "user": result["user"],
    }


@router.get("/oauth/{provider}/callback", name="oauth_callback")
def oauth_callback(
    provider: str,
    request: Request,
    response: Response,
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    provider = _check_provider(provider)
    state_data = _verify_oauth_payload(state, "oauth_state")
    if state_data.get("provider") != provider:
        raise HTTPException(status_code=400, detail="OAuth state không hợp lệ")

    redirect_uri = _oauth_redirect_uri(provider, request)
    profile = (
        _exchange_google(code, redirect_uri)
        if provider == "google"
        else _exchange_facebook(code, redirect_uri)
    )
    try:
        result = _complete_oauth(provider, profile, db)
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        if exc.status_code == 409 and detail.get("code") == "REQUIRE_PASSWORD_LINK":
            link_token = detail.get("link_token")
            email = detail.get("email")
            if isinstance(link_token, str) and isinstance(email, str):
                redirect = RedirectResponse(
                    url=f"{settings.FRONTEND_URL.rstrip('/')}/login?"
                    + urlencode(
                        {
                            "oauth_link": "1",
                            "provider": provider,
                            "email": email,
                        }
                    ),
                    status_code=302,
                )
                redirect.set_cookie(
                    "oauth_link_token",
                    link_token,
                    httponly=True,
                    samesite="lax",
                    max_age=600,
                    secure=not settings.DEBUG,
                )
                return redirect
        raise

    query = urlencode({"oauth_token": result["access_token"]})
    redirect = RedirectResponse(
        url=f"{settings.FRONTEND_URL.rstrip('/')}/account?{query}",
        status_code=302,
    )
    redirect.set_cookie(
        "oauth_session",
        result["access_token"],
        httponly=True,
        samesite="lax",
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
        secure=not settings.DEBUG,
    )
    return redirect


@router.post("/oauth/link")
def oauth_link(
    payload: OAuthLinkRequest,
    oauth_link_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    provider = _check_provider(payload.provider)
    token = payload.link_token or oauth_link_token
    if not token:
        raise HTTPException(
            status_code=400, detail="Phiên liên kết OAuth đã hết hạn hoặc không hợp lệ"
        )

    data = _verify_oauth_payload(token, "oauth_link")
    email = str(payload.email).strip().lower()
    if data.get("provider") != provider or data.get("email") != email:
        raise HTTPException(status_code=400, detail="Thông tin liên kết không khớp")

    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Mật khẩu không đúng")
    if user.account_status == "LOCKED":
        raise HTTPException(status_code=403, detail="Tài khoản của bạn đã bị khóa")

    provider_user_id = str(data["provider_user_id"])
    existing = db.scalar(
        select(OAuthAccount).where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_user_id == provider_user_id,
        )
    )
    if existing and existing.user_id != user.id:
        raise HTTPException(
            status_code=409,
            detail="Tài khoản xã hội này đã được liên kết với tài khoản khác",
        )
    if not existing:
        db.add(
            OAuthAccount(
                user_id=user.id,
                provider=provider,
                provider_user_id=provider_user_id,
                provider_email=email,
            )
        )

    now = datetime.now(timezone.utc)
    user.is_verified = True
    user.verified_at = user.verified_at or now
    user.email_verified_at = user.email_verified_at or now
    user.last_login_at = now
    db.commit()

    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": _user_payload(user),
        "message": f"Đã liên kết tài khoản {provider.title()} thành công",
    }
