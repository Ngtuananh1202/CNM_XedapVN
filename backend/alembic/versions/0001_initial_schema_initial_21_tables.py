"""initial_21_tables

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-29
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Sequence, Union

from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA_SQL_PATH = Path(__file__).resolve().parents[2] / "sql" / "schema_postgres.sql"


def upgrade() -> None:
    raw_sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    # Alembic tự quản lý transaction, bỏ BEGIN;/COMMIT; để không commit sớm
    sql_body = re.sub(
        r"^\s*(BEGIN|COMMIT)\s*;\s*$",
        "",
        raw_sql,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    # Dùng exec_driver_sql để psycopg thực thi nhiều câu lệnh DDL + trigger PL/pgSQL
    op.get_bind().exec_driver_sql(sql_body)


def downgrade() -> None:
    op.get_bind().exec_driver_sql(
        """
        DROP TABLE IF EXISTS
            password_reset_otps,
            oauth_accounts,
            email_verification_tokens,
            chat_faqs,
            chat_message_products,
            chat_messages,
            chat_conversations,
            email_logs,
            payments,
            order_status_logs,
            order_items,
            orders,
            vouchers,
            cart_items,
            stock_movements,
            product_images,
            product_variants,
            products,
            categories,
            user_addresses,
            user_sessions,
            user_tokens,
            social_accounts,
            users
        CASCADE;

        DROP FUNCTION IF EXISTS set_updated_at() CASCADE;

        DROP TYPE IF EXISTS
            chat_sender_type_enum,
            chat_conversation_status_enum,
            email_status_enum,
            email_type_enum,
            refund_status_enum,
            payment_status_enum,
            order_payment_status_enum,
            order_status_enum,
            voucher_discount_type_enum,
            stock_movement_type_enum,
            product_type_enum,
            user_token_purpose_enum,
            social_provider_enum,
            account_status_enum,
            user_role
        CASCADE;
        """
    )