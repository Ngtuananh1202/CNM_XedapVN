from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.schemas.chat import (
    ConversationCreateRequest,
    ConversationDetailOut,
    ConversationOwnerRequest,
    ConversationSummaryOut,
    SendMessageRequest,
    SendMessageResponse,
    TrackClickResponse,
)
from app.services import chat_service
from app.services.chat_service import (
    ConversationAccessDeniedError,
    ConversationClosedError,
    ConversationNotFoundError,
)

router = APIRouter(prefix="/chat", tags=["Chatbot RAG"])

GUEST_SESSION_COOKIE = "veloyellow_guest_session"
GUEST_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 ngày
_optional_bearer = HTTPBearer(auto_error=False)


def _handle_chat_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ConversationNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ConversationAccessDeniedError):
        return HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, (ConversationClosedError, ValueError)):
        return HTTPException(status_code=400, detail=str(exc))
    return HTTPException(status_code=500, detail="Lỗi xử lý yêu cầu chatbot.")


def _get_optional_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    oauth_session: str | None = Cookie(default=None),
) -> int | None:
    token = credentials.credentials if credentials is not None else oauth_session
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        return int(sub) if sub else None
    except Exception:
        return None


def _resolve_guest_session_id(
    explicit_guest_id: str | None,
    cookie_guest_id: str | None,
) -> str | None:
    if explicit_guest_id is not None:
        return chat_service.validate_guest_session_id(explicit_guest_id)
    if cookie_guest_id is not None:
        try:
            return chat_service.validate_guest_session_id(cookie_guest_id)
        except ValueError:
            return None
    return None


def _set_guest_cookie(response: Response, guest_session_id: str | None) -> None:
    if not guest_session_id:
        return
    response.set_cookie(
        key=GUEST_SESSION_COOKIE,
        value=guest_session_id,
        max_age=GUEST_COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        path="/",
    )


@router.post("/conversations", response_model=ConversationSummaryOut, status_code=201)
def create_conversation(
    payload: ConversationCreateRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or payload.user_id
        effective_guest_id = _resolve_guest_session_id(
            payload.guest_session_id, guest_cookie
        )
        conv = chat_service.create_conversation(
            db,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
        _set_guest_cookie(response, conv.guest_session_id)
        return conv
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.get("/conversations", response_model=list[ConversationSummaryOut])
def list_conversations(
    guest_session_id: str | None = Query(default=None, min_length=64, max_length=64),
    user_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or user_id
        effective_guest_id = _resolve_guest_session_id(guest_session_id, guest_cookie)
        return chat_service.list_conversations(
            db,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationDetailOut,
)
def get_conversation_messages(
    conversation_id: int,
    guest_session_id: str | None = Query(default=None, min_length=64, max_length=64),
    user_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or user_id
        effective_guest_id = _resolve_guest_session_id(guest_session_id, guest_cookie)
        conv, messages = chat_service.get_conversation_with_messages(
            db,
            conversation_id,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
        return ConversationDetailOut(conversation=conv, messages=messages)
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=SendMessageResponse,
)
def send_message(
    conversation_id: int,
    payload: SendMessageRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or payload.user_id
        effective_guest_id = _resolve_guest_session_id(
            payload.guest_session_id, guest_cookie
        )
        result = chat_service.send_message(
            db,
            conversation_id,
            message_text=payload.message_text,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
        _set_guest_cookie(response, result.conversation.guest_session_id)
        return result
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.post(
    "/conversations/{conversation_id}/close",
    response_model=ConversationSummaryOut,
)
def close_conversation(
    conversation_id: int,
    payload: ConversationOwnerRequest,
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or payload.user_id
        effective_guest_id = _resolve_guest_session_id(
            payload.guest_session_id, guest_cookie
        )
        return chat_service.close_conversation(
            db,
            conversation_id,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.post(
    "/messages/{message_id}/products/{variant_id}/click",
    response_model=TrackClickResponse,
)
def track_product_click(
    message_id: int,
    variant_id: int,
    payload: ConversationOwnerRequest,
    db: Session = Depends(get_db),
    current_user_id: int | None = Depends(_get_optional_user_id),
    guest_cookie: str | None = Cookie(default=None, alias=GUEST_SESSION_COOKIE),
):
    try:
        effective_user_id = current_user_id or payload.user_id
        effective_guest_id = _resolve_guest_session_id(
            payload.guest_session_id, guest_cookie
        )
        clicked_at = chat_service.track_product_click(
            db,
            message_id,
            variant_id,
            user_id=effective_user_id,
            guest_session_id=effective_guest_id,
        )
        return TrackClickResponse(
            message_id=message_id,
            variant_id=variant_id,
            clicked_at=clicked_at,
        )
    except Exception as exc:
        raise _handle_chat_error(exc) from exc
