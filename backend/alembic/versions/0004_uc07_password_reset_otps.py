"""UC-07 password reset OTP

Revision ID: 0004_uc07_password_reset_otps
Revises: 0003_uc06_oauth_accounts
"""

import sqlalchemy as sa
from alembic import op

revision = "0004_uc07_password_reset_otps"
down_revision = "0003_uc06_oauth_accounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "password_reset_otps",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_password_reset_otps_user", ondelete="CASCADE"),
        sa.CheckConstraint("attempts >= 0", name="chk_password_reset_attempts"),
    )
    op.create_index(
        "idx_password_reset_otps_user_created",
        "password_reset_otps",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_password_reset_otps_user_created", table_name="password_reset_otps")
    op.drop_table("password_reset_otps")
