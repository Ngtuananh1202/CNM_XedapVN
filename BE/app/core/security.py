import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from app.schemas import AdminLogin


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/admin/auth/login")


def create_admin_token(email: str) -> str:
    secret_key = os.getenv("SECRET_KEY", "")
    if len(secret_key) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SECRET_KEY must contain at least 32 characters",
        )
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    )
    return jwt.encode(
        {"sub": email, "role": "admin", "exp": expires},
        secret_key,
        algorithm=os.getenv("ALGORITHM", "HS256"),
    )


def authenticate_admin(credentials: AdminLogin) -> str:
    email = os.getenv("ADMIN_EMAIL", "")
    password = os.getenv("ADMIN_PASSWORD", "")
    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin credentials are not configured",
        )
    if not (
        hmac.compare_digest(
            credentials.email.strip().lower().encode("utf-8"),
            email.strip().lower().encode("utf-8"),
        )
        and hmac.compare_digest(
            credentials.password.encode("utf-8"),
            password.encode("utf-8"),
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return email.strip().lower()


def require_admin(token: Annotated[str, Depends(oauth2_scheme)]) -> dict[str, str]:
    try:
        payload = jwt.decode(
            token,
            os.getenv("SECRET_KEY", ""),
            algorithms=[os.getenv("ALGORITHM", "HS256")],
        )
        email = payload.get("sub")
        if not email or payload.get("role") != "admin":
            raise HTTPException(status_code=401, detail="Invalid admin token")
        return {"email": str(email), "role": "admin"}
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired admin token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc