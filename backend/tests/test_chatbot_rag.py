from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

# Đặt biến môi trường tối thiểu trước khi import app.core.config
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/postgres")
os.environ.setdefault("GEMINI_API_KEY", "")

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.chat_conversation import ChatConversation  # noqa: E402
from app.models.chat_faq import ChatFaq  # noqa: E402
from app.models.knowledge_chunk import KnowledgeChunk  # noqa: E402
from app.services import chat_service  # noqa: E402
from app.services.chat_service import (  # noqa: E402
    ConversationAccessDeniedError,
    extract_budget_vnd,
    extract_height_cm,
    extract_riding_need,
    generate_guest_session_id,
    retrieve_knowledge_chunks,
    send_message,
    verify_conversation_owner,
)
from app.services.embedding_service import EmbeddingNotConfiguredError  # noqa: E402
from app.services.ingestion_service import (  # noqa: E402
    ChunkCandidate,
    ingest_all,
    normalize_vietnamese_text,
    split_markdown_chunks,
)
from app.services.llm_service import LLMNotConfiguredError  # noqa: E402


class FakeEmbedder:
    dimension = 768

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed_text(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]:
        self.calls.append([text])
        return [0.01] * self.dimension

    def embed_batch(
        self, texts: list[str], *, task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> list[list[float]]:
        self.calls.append(list(texts))
        return [[0.01] * self.dimension for _ in texts]


class UnconfiguredEmbedder:
    dimension = 768

    def embed_text(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]:
        raise EmbeddingNotConfiguredError("Thiếu GEMINI_API_KEY")

    def embed_batch(
        self, texts: list[str], *, task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> list[list[float]]:
        raise EmbeddingNotConfiguredError("Thiếu GEMINI_API_KEY")


class UnconfiguredLLM:
    def generate_answer(self, *, system_instruction: str, user_prompt: str) -> str:
        raise LLMNotConfiguredError("Thiếu GEMINI_API_KEY")


def test_extract_height_cm_variants():
    assert extract_height_cm("Mình cao 1m72") == 172
    assert extract_height_cm("Chiều cao 1,68m") == 168
    assert extract_height_cm("cao 1.75m tư vấn giúp") == 175
    assert extract_height_cm("Mình 170cm") == 170
    assert extract_height_cm("1m7 đi phố") == 170
    assert extract_height_cm("Không có chiều cao") is None


def test_extract_budget_vnd_variants():
    assert extract_budget_vnd("ngân sách 20 triệu") == (None, Decimal("20000000"))
    assert extract_budget_vnd("tầm 15-20 triệu") == (
        Decimal("15000000"),
        Decimal("20000000"),
    )
    assert extract_budget_vnd("15 đến 20tr") == (Decimal("15000000"), Decimal("20000000"))
    assert extract_budget_vnd("dưới 15tr") == (None, Decimal("15000000"))
    b_min, b_max = extract_budget_vnd("ngân sách khoảng 20 triệu")
    assert b_min == Decimal("15000000")
    assert b_max == Decimal("22000000")


def test_extract_riding_need():
    assert extract_riding_need("đạp đường trường") == "đường trường"
    assert extract_riding_need("xe địa hình MTB") == "địa hình"
    assert extract_riding_need("đi phố đi làm") == "đi phố"
    assert extract_riding_need("gợi ý phụ tùng mũ bảo hiểm") == "phụ tùng"


def test_markdown_chunking_and_hash_idempotency():
    raw = "# Chính sách bảo hành\n" + ("bảo hành khung sườn 24 tháng " * 220)
    chunks = split_markdown_chunks(raw, max_words=350, overlap_words=50)
    assert len(chunks) >= 2
    assert chunks[0][0] == "Chính sách bảo hành"

    c1 = ChunkCandidate(
        source_type="FAQ",
        source_id="WARRANTY",
        chunk_index=0,
        title="Bảo hành",
        content=normalize_vietnamese_text("Bảo hành 24 tháng"),
        chunk_metadata={"faq_code": "WARRANTY"},
    )
    c2 = ChunkCandidate(
        source_type="FAQ",
        source_id="WARRANTY",
        chunk_index=0,
        title="Bảo hành",
        content=normalize_vietnamese_text("Bảo hành 24 tháng"),
        chunk_metadata={"faq_code": "WARRANTY"},
    )
    assert c1.content_hash == c2.content_hash


def test_ingest_all_idempotent_skips_unchanged_and_removes_deleted(monkeypatch):
    faq_candidate = ChunkCandidate(
        source_type="FAQ",
        source_id="WARRANTY",
        chunk_index=0,
        title="Bảo hành",
        content="Bảo hành 24 tháng",
        chunk_metadata={"source_type": "FAQ"},
    )
    stale_row = KnowledgeChunk(
        source_type="FAQ",
        source_id="OLD_FAQ",
        chunk_index=0,
        title="Cũ",
        content="Cũ",
        chunk_metadata={},
        embedding=[0.01] * 768,
        content_hash="oldhash",
        is_active=True,
    )
    existing_same = KnowledgeChunk(
        source_type="FAQ",
        source_id="WARRANTY",
        chunk_index=0,
        title="Bảo hành",
        content="Bảo hành 24 tháng",
        chunk_metadata={"source_type": "FAQ"},
        embedding=[0.01] * 768,
        content_hash=faq_candidate.content_hash,
        is_active=True,
    )

    monkeypatch.setattr(
        "app.services.ingestion_service.build_faq_candidates",
        lambda db: (1, [faq_candidate]),
    )
    monkeypatch.setattr(
        "app.services.ingestion_service.build_product_candidates",
        lambda db: (0, []),
    )
    monkeypatch.setattr(
        "app.services.ingestion_service.build_policy_candidates",
        lambda knowledge_dir=None: (0, []),
    )

    fake_db = MagicMock()
    fake_db.execute.return_value.scalars.return_value.all.return_value = [
        existing_same,
        stale_row,
    ]
    embedder = FakeEmbedder()

    report = ingest_all(fake_db, embedder=embedder, knowledge_dir=None)
    assert report.skipped == 1
    assert report.removed == 1
    assert report.created == 0
    assert report.updated == 0
    assert embedder.calls == []
    fake_db.delete.assert_called_once_with(stale_row)
    fake_db.commit.assert_called_once()


def test_ownership_check_blocks_other_guest_or_user():
    guest_a = generate_guest_session_id()
    guest_b = generate_guest_session_id()
    conv = ChatConversation(id=1, guest_session_id=guest_a, status="OPEN")

    verify_conversation_owner(conv, user_id=None, guest_session_id=guest_a)
    with pytest.raises(ConversationAccessDeniedError):
        verify_conversation_owner(conv, user_id=None, guest_session_id=guest_b)
    with pytest.raises(ConversationAccessDeniedError):
        verify_conversation_owner(conv, user_id=99, guest_session_id=None)


def test_retrieve_degrades_when_knowledge_chunks_missing(monkeypatch):
    monkeypatch.setattr(
        "app.services.chat_service._knowledge_chunks_table_exists",
        lambda db: False,
    )
    faq = ChatFaq(
        id=1,
        code="WARRANTY_POLICY",
        title="Chính sách bảo hành",
        keywords="bảo hành, khung sườn",
        answer="Bảo hành khung sườn 24 tháng.",
        sort_order=1,
        is_active=True,
    )
    fake_db = MagicMock()
    fake_db.execute.return_value.scalars.return_value.all.return_value = [faq]

    chunks, used_vector = retrieve_knowledge_chunks(
        fake_db,
        query_text="Chính sách bảo hành xe đạp",
        embedder=UnconfiguredEmbedder(),
        matched_product_ids=[],
    )
    assert used_vector is False
    assert len(chunks) == 1
    assert "24 tháng" in chunks[0].content


def test_send_message_degraded_mode_saves_messages_and_products(monkeypatch):
    guest_id = generate_guest_session_id()
    conv = ChatConversation(
        id=10,
        guest_session_id=guest_id,
        status="OPEN",
        created_at=datetime.now(UTC),
    )
    product = SimpleNamespace(
        id=5,
        name="VeloYellow Strada R1 [DEMO]",
        slug="veloyellow-strada-r1-demo",
        product_type="BIKE",
        category=SimpleNamespace(name="Xe đạp đường trường"),
        images=[SimpleNamespace(image_url="https://example.com/bike.jpg", is_primary=True)],
        technical_specs={"frame_material": "Nhôm 6061"},
    )
    variant = SimpleNamespace(
        id=55,
        product_id=5,
        product=product,
        frame_size="M (51)",
        color="Vàng Đen",
        price=Decimal("18500000"),
        stock_quantity=8,
        stock_reserved=0,
    )

    monkeypatch.setattr(
        "app.services.chat_service.find_matching_variants",
        lambda db, **kwargs: [variant],
    )
    monkeypatch.setattr(
        "app.services.chat_service.retrieve_knowledge_chunks",
        lambda db, **kwargs: ([], False),
    )
    monkeypatch.setattr(
        "app.services.chat_service.build_conversation_summary",
        lambda db, c: chat_service.ConversationSummaryOut(
            id=c.id,
            guest_session_id=c.guest_session_id,
            user_id=c.user_id,
            title="Mình cao 1m72, ngân sách khoảng 20 triệu...",
            subtitle="Đề xuất: VeloYellow Strada R1 [DEMO]",
            rider_height_cm=c.rider_height_cm,
            budget_min=c.budget_min,
            budget_max=c.budget_max,
            status="OPEN",
            last_message_at=c.last_message_at,
            created_at=c.created_at,
        ),
    )

    fake_db = MagicMock()
    fake_db.get.return_value = conv
    fake_db.execute.return_value.scalars.return_value.all.return_value = []

    next_id = {"val": 100}

    def fake_flush():
        for call in fake_db.add.call_args_list:
            obj = call.args[0]
            if getattr(obj, "id", None) is None:
                next_id["val"] += 1
                obj.id = next_id["val"]
            if getattr(obj, "created_at", None) is None and hasattr(obj, "created_at"):
                obj.created_at = datetime.now(UTC)

    fake_db.flush.side_effect = fake_flush

    res = send_message(
        fake_db,
        10,
        message_text="Mình cao 1m72, ngân sách khoảng 20 triệu để đạp đường trường.",
        guest_session_id=guest_id,
        embedder=UnconfiguredEmbedder(),
        llm=UnconfiguredLLM(),
    )

    assert res.mode == "degraded_fallback"
    assert conv.rider_height_cm == 172
    assert conv.budget_min == Decimal("15000000")
    assert conv.budget_max == Decimal("22000000")
    assert len(res.bot_message.recommended_products) == 1
    assert res.bot_message.recommended_products[0].variant_id == 55
    assert "VeloYellow Strada R1" in res.bot_message.message_text


def test_chat_api_routes_registered_and_validation():
    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        openapi = client.get("/openapi.json").json()
        paths = openapi["paths"]
        assert "/api/v1/chat/conversations" in paths
        assert "/api/v1/chat/conversations/{conversation_id}/messages" in paths
        assert "/api/v1/chat/conversations/{conversation_id}/close" in paths
        assert "/api/v1/chat/messages/{message_id}/products/{variant_id}/click" in paths
    finally:
        app.dependency_overrides.clear()


def test_guest_cookie_allows_own_conversation_and_blocks_other_guest(monkeypatch):
    guest_a = generate_guest_session_id()
    guest_b = generate_guest_session_id()
    conv = ChatConversation(
        id=1,
        user_id=None,
        guest_session_id=guest_a,
        status="OPEN",
        created_at=datetime.now(UTC),
    )

    monkeypatch.setattr(
        "app.services.chat_service._knowledge_chunks_table_exists",
        lambda db: False,
    )
    monkeypatch.setattr(
        "app.services.chat_service.build_conversation_summary",
        lambda db, c: chat_service.ConversationSummaryOut(
            id=c.id,
            guest_session_id=c.guest_session_id,
            user_id=c.user_id,
            title="Chính sách bảo hành",
            subtitle=None,
            rider_height_cm=c.rider_height_cm,
            budget_min=c.budget_min,
            budget_max=c.budget_max,
            status="OPEN",
            last_message_at=c.last_message_at,
            created_at=c.created_at,
        ),
    )

    fake_db = MagicMock()
    fake_db.get.return_value = conv
    fake_db.execute.return_value.scalars.return_value.all.return_value = []
    next_id = {"val": 200}

    def fake_flush():
        for call in fake_db.add.call_args_list:
            obj = call.args[0]
            if getattr(obj, "id", None) is None:
                next_id["val"] += 1
                obj.id = next_id["val"]
            if getattr(obj, "created_at", None) is None and hasattr(obj, "created_at"):
                obj.created_at = datetime.now(UTC)

    fake_db.flush.side_effect = fake_flush

    def fake_refresh(obj):
        if getattr(obj, "id", None) is None:
            obj.id = 1
        if getattr(obj, "created_at", None) is None and hasattr(obj, "created_at"):
            obj.created_at = datetime.now(UTC)
        if getattr(obj, "status", None) is None and hasattr(obj, "status"):
            obj.status = "OPEN"

    fake_db.refresh.side_effect = fake_refresh

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        # 1. Tạo hội thoại mới không truyền guest_session_id -> server sinh và trả cookie
        client_owner = TestClient(app)
        create_res = client_owner.post("/api/v1/chat/conversations", json={})
        assert create_res.status_code == 201
        assert "veloyellow_guest_session" in create_res.cookies
        assert len(create_res.json()["guest_session_id"]) == 64

        # 2. Khách gửi tin nhắn vào hội thoại của mình chỉ bằng cookie (không cần body guest_session_id)
        client_cookie_owner = TestClient(app, cookies={"veloyellow_guest_session": guest_a})
        ok_res = client_cookie_owner.post(
            "/api/v1/chat/conversations/1/messages",
            json={"message_text": "Chính sách bảo hành"},
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["user_message"]["message_text"] == "Chính sách bảo hành"

        # 3. Khách khác (cookie đổi/mất) gửi vào hội thoại id=1 vẫn bị chặn 403
        client_other = TestClient(app, cookies={"veloyellow_guest_session": guest_b})
        denied_other = client_other.post(
            "/api/v1/chat/conversations/1/messages",
            json={"message_text": "Xin chào"},
        )
        assert denied_other.status_code == 403

        # 4. Khách không có cookie lẫn guest_session_id gửi vào hội thoại id=1 vẫn bị chặn 403
        client_anon = TestClient(app)
        denied_anon = client_anon.post(
            "/api/v1/chat/conversations/1/messages",
            json={"message_text": "Xin chào"},
        )
        assert denied_anon.status_code == 403

        # 5. Đóng hội thoại với guest session cũ không khớp trả 403 để frontend tạo hội thoại mới
        close_denied = client_other.post(
            "/api/v1/chat/conversations/1/close",
            json={},
        )
        assert close_denied.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_faq_fallback_strips_raw_chunk_labels_and_duplicate_title():
    raw_chunk = chat_service.RetrievedChunk(
        source_type="FAQ",
        title="Chính sách bảo hành xe đạp VeloYellow",
        content=(
            "Chính sách bảo hành xe đạp VeloYellow\n"
            "Từ khóa: bảo hành, bảo dưỡng, sửa chữa\n"
            "Nội dung: VeloYellow bảo hành khung sườn từ 18 đến 24 tháng."
        ),
    )
    ans = chat_service._build_fallback_answer(
        user_text="Chính sách bảo hành",
        height_cm=None,
        budget_min=None,
        budget_max=None,
        need=None,
        variants=[],
        chunks=[raw_chunk],
    )
    assert ans.startswith("Chính sách bảo hành xe đạp VeloYellow:\n")
    assert ans.count("Chính sách bảo hành xe đạp VeloYellow") == 1
    assert "Từ khóa:" not in ans
    assert "Nội dung:" not in ans
    assert "18 đến 24 tháng" in ans


def test_send_message_uses_llm_when_configured_for_faq(monkeypatch):
    class FakeLLM:
        def generate_answer(self, *, system_instruction: str, user_prompt: str) -> str:
            assert "18 đến 24 tháng" in user_prompt
            return "VeloYellow bảo hành khung sườn từ 18 đến 24 tháng tùy dòng xe và miễn phí căn chỉnh 6 tháng đầu."

    guest_id = generate_guest_session_id()
    conv = ChatConversation(
        id=11,
        guest_session_id=guest_id,
        status="OPEN",
        created_at=datetime.now(UTC),
    )
    faq_chunk = chat_service.RetrievedChunk(
        source_type="FAQ",
        title="Chính sách bảo hành xe đạp VeloYellow",
        content="VeloYellow bảo hành khung sườn từ 18 đến 24 tháng.",
    )
    monkeypatch.setattr(
        "app.services.chat_service.retrieve_knowledge_chunks",
        lambda db, **kwargs: ([faq_chunk], True),
    )
    monkeypatch.setattr(
        "app.services.chat_service.build_conversation_summary",
        lambda db, c: chat_service.ConversationSummaryOut(
            id=c.id,
            guest_session_id=c.guest_session_id,
            user_id=c.user_id,
            title="Chính sách bảo hành",
            subtitle=None,
            rider_height_cm=c.rider_height_cm,
            budget_min=c.budget_min,
            budget_max=c.budget_max,
            status="OPEN",
            last_message_at=c.last_message_at,
            created_at=c.created_at,
        ),
    )

    fake_db = MagicMock()
    fake_db.get.return_value = conv
    fake_db.execute.return_value.scalars.return_value.all.return_value = []
    next_id = {"val": 300}

    def fake_flush():
        for call in fake_db.add.call_args_list:
            obj = call.args[0]
            if getattr(obj, "id", None) is None:
                next_id["val"] += 1
                obj.id = next_id["val"]
            if getattr(obj, "created_at", None) is None and hasattr(obj, "created_at"):
                obj.created_at = datetime.now(UTC)

    fake_db.flush.side_effect = fake_flush

    res = send_message(
        fake_db,
        11,
        message_text="Chính sách bảo hành",
        guest_session_id=guest_id,
        embedder=FakeEmbedder(),
        llm=FakeLLM(),
    )
    assert res.mode == "rag_llm"
    assert "Từ khóa:" not in res.bot_message.message_text
    assert "18 đến 24 tháng" in res.bot_message.message_text

