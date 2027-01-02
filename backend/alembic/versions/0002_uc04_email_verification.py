"""UC-04 email verification

Revision ID: 0002_uc04_email_verification
Revises: 0001_initial_schema
Create Date: 2026-12-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_uc04_email_verification"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("users", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        """
        UPDATE users
        SET is_verified = TRUE,
            verified_at = COALESCE(verified_at, email_verified_at)
        WHERE email_verified_at IS NOT NULL
        """
    )
    op.create_table(
        "email_verification_tokens",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_email_verify_token_user", ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash"),
        sa.CheckConstraint("expires_at > created_at", name="chk_email_verify_token_expiry"),
    )
    op.create_index("idx_email_verify_token_lookup", "email_verification_tokens", ["token_hash", "expires_at"])


def downgrade() -> None:
    op.drop_index("idx_email_verify_token_lookup", table_name="email_verification_tokens")
    op.drop_table("email_verification_tokens")
    op.drop_column("users", "verified_at")
    op.drop_column("users", "is_verified")
