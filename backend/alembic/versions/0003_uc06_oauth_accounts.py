"""UC-06 OAuth accounts

Revision ID: 0003_uc06_oauth_accounts
Revises: 0002_uc04_email_verification
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_uc06_oauth_accounts"
down_revision = "0002_uc04_email_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "oauth_accounts",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("provider_user_id", sa.String(length=120), nullable=False),
        sa.Column("provider_email", sa.String(length=191), nullable=True),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_oauth_accounts_user", ondelete="CASCADE"),
        sa.UniqueConstraint("provider", "provider_user_id", name="uq_oauth_provider_uid"),
        sa.CheckConstraint("provider IN ('google', 'facebook')", name="chk_oauth_provider"),
        sa.CheckConstraint("provider_email IS NULL OR provider_email = LOWER(provider_email)", name="chk_oauth_email_lower"),
    )


def downgrade() -> None:
    op.drop_table("oauth_accounts")
