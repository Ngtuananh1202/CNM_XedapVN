"""UC-03 knowledge_chunks pgvector

Revision ID: 0005_uc03_knowledge_chunks_pgvector
Revises: 0004_uc07_password_reset_otps
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = "0005_uc03_knowledge_chunks_pgvector"
down_revision = "0004_uc07_password_reset_otps"
branch_labels = None
depends_on = None

# Số chiều cố định khớp KNOWLEDGE_EMBEDDING_DIM = 768 trong app/models/knowledge_chunk.py
KNOWLEDGE_EMBEDDING_DIM = 768


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("source_type", sa.String(length=30), nullable=False),
        sa.Column("source_id", sa.String(length=120), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("product_id", sa.BigInteger(), nullable=True),
        sa.Column("variant_id", sa.BigInteger(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("chunk_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("embedding", Vector(KNOWLEDGE_EMBEDDING_DIM), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_knowledge_chunks_product",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_knowledge_chunks_variant",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "source_type IN ('FAQ', 'PRODUCT', 'POLICY')",
            name="ck_knowledge_chunks_source_type",
        ),
        sa.CheckConstraint("chunk_index >= 0", name="ck_knowledge_chunks_chunk_index"),
        sa.UniqueConstraint(
            "source_type",
            "source_id",
            "chunk_index",
            name="uq_knowledge_chunks_source_chunk",
        ),
    )

    op.create_index(
        "ix_knowledge_chunks_active_source",
        "knowledge_chunks",
        ["is_active", "source_type"],
    )
    op.create_index(
        "ix_knowledge_chunks_product_id",
        "knowledge_chunks",
        ["product_id"],
    )
    op.create_index(
        "ix_knowledge_chunks_content_hash",
        "knowledge_chunks",
        ["content_hash"],
    )
    op.create_index(
        "ix_knowledge_chunks_embedding_hnsw",
        "knowledge_chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_knowledge_chunks_embedding_hnsw", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_content_hash", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_product_id", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_active_source", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")

