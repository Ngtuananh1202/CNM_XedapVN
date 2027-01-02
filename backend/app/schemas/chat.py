from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ProductRecommendationCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    variant_id: int
    product_id: int
    product_name: str
    product_slug: str
    image_url: str | None = None
    frame_size: str | None = None
    color: str | None = None
    bike_type: str
    frame_material: str | None = None
    price: Decimal
    in_stock: bool
    stock_available: int
    display_order: int = 1
    clicked_at: datetime | None = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sender_type: Literal["USER", "BOT"]
    message_text: str
    created_at: datetime
    recommended_products: list[ProductRecommendationCard] = Field(default_factory=list)


class ConversationCreateRequest(BaseModel):
    guest_session_id: str | None = Field(default=None, min_length=64, max_length=64)
    user_id: int | None = Field(default=None, gt=0)


class ConversationSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    guest_session_id: str | None = None
    user_id: int | None = None
    title: str
    subtitle: str | None = None
    rider_height_cm: int | None = None
    budget_min: Decimal | None = None
    budget_max: Decimal | None = None
    status: Literal["OPEN", "CLOSED"]
    last_message_at: datetime | None = None
    created_at: datetime


class ConversationDetailOut(BaseModel):
    conversation: ConversationSummaryOut
    messages: list[ChatMessageOut] = Field(default_factory=list)


class SendMessageRequest(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=2000)
    guest_session_id: str | None = Field(default=None, min_length=64, max_length=64)
    user_id: int | None = Field(default=None, gt=0)


class SendMessageResponse(BaseModel):
    conversation: ConversationSummaryOut
    user_message: ChatMessageOut
    bot_message: ChatMessageOut
    mode: Literal["rag_llm", "degraded_fallback"]
    retrieved_chunks_count: int = 0


class ConversationOwnerRequest(BaseModel):
    guest_session_id: str | None = Field(default=None, min_length=64, max_length=64)
    user_id: int | None = Field(default=None, gt=0)


class TrackClickResponse(BaseModel):
    message_id: int
    variant_id: int
    clicked_at: datetime

