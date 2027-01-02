from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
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


def _handle_chat_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ConversationNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ConversationAccessDeniedError):
        return HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, (ConversationClosedError, ValueError)):
        return HTTPException(status_code=400, detail=str(exc))
    return HTTPException(status_code=500, detail="Lỗi xử lý yêu cầu chatbot.")


@router.post("/conversations", response_model=ConversationSummaryOut, status_code=201)
def create_conversation(
    payload: ConversationCreateRequest,
    db: Session = Depends(get_db),
):
    try:
        return chat_service.create_conversation(
            db,
            user_id=payload.user_id,
            guest_session_id=payload.guest_session_id,
        )
    except Exception as exc:
        raise _handle_chat_error(exc) from exc


@router.get("/conversations", response_model=list[ConversationSummaryOut])
def list_conversations(
    guest_session_id: str | None = Query(default=None, min_length=64, max_length=64),
    user_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    try:
        return chat_service.list_conversations(
            db,
            user_id=user_id,
            guest_session_id=guest_session_id,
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
):
    try:
        conv, messages = chat_service.get_conversation_with_messages(
            db,
            conversation_id,
            user_id=user_id,
            guest_session_id=guest_session_id,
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
    db: Session = Depends(get_db),
):
    try:
        return chat_service.send_message(
            db,
            conversation_id,
            message_text=payload.message_text,
            user_id=payload.user_id,
            guest_session_id=payload.guest_session_id,
        )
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
):
    try:
        return chat_service.close_conversation(
            db,
            conversation_id,
            user_id=payload.user_id,
            guest_session_id=payload.guest_session_id,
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
):
    try:
        clicked_at = chat_service.track_product_click(
            db,
            message_id,
            variant_id,
            user_id=payload.user_id,
            guest_session_id=payload.guest_session_id,
        )
        return TrackClickResponse(
            message_id=message_id,
            variant_id=variant_id,
            clicked_at=clicked_at,
        )
    except Exception as exc:
        raise _handle_chat_error(exc) from exc

