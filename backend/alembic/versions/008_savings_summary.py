"""Savings summary tables and permissions

Revision ID: 008
Revises: 007
Create Date: 2026-04-08 00:00:00.000000

Adds:
  - savings_summaries table
  - savings_summary_items table
  - savings permissions (read, create, delete)
  - Role-permission assignments
"""
from typing import Sequence, Union

import hashlib
import uuid as _uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Deterministic role IDs (must match 005_seed_data.py)
ROLE_SUPER_ADMIN = "00000000-0000-4000-a000-000000000001"
ROLE_ADMIN = "00000000-0000-4000-a000-000000000002"
ROLE_ANALYST = "00000000-0000-4000-a000-000000000003"
ROLE_VIEWER = "00000000-0000-4000-a000-000000000004"

PERMISSIONS = [
    ("savings", "read", "View savings summaries"),
    ("savings", "create", "Create savings summaries from chat"),
    ("savings", "delete", "Delete savings summaries"),
]

ROLE_PERMS = {
    ROLE_SUPER_ADMIN: [("savings", "read"), ("savings", "create"), ("savings", "delete")],
    ROLE_ADMIN: [("savings", "read"), ("savings", "create"), ("savings", "delete")],
    ROLE_ANALYST: [("savings", "read"), ("savings", "create"), ("savings", "delete")],
    ROLE_VIEWER: [("savings", "read")],
}


def _perm_id(resource: str, action: str) -> str:
    key = f"{resource}.{action}"
    h = hashlib.md5(key.encode()).hexdigest()
    return str(_uuid.UUID(h))


def upgrade() -> None:
    # -- Tables --
    op.create_table(
        "savings_summaries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),
        sa.Column("total_immediate_savings", sa.Numeric(15, 2), nullable=True),
        sa.Column("total_monthly_savings", sa.Numeric(15, 2), nullable=True),
        sa.Column("total_annual_savings", sa.Numeric(15, 2), nullable=True),
        sa.Column("ai_analysis", sa.Text, nullable=True),
        sa.Column("recommendation", sa.Text, nullable=True),
        sa.Column("source_chat_session_id", UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "savings_summary_items",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("summary_id", UUID(as_uuid=True), sa.ForeignKey("savings_summaries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("component", sa.String(255), nullable=False),
        sa.Column("service_type", sa.String(100), nullable=False),
        sa.Column("action", sa.String(255), nullable=False),
        sa.Column("effort", sa.String(20), nullable=False),
        sa.Column("current_monthly_cost", sa.Numeric(15, 2), nullable=False),
        sa.Column("savings_monthly", sa.Numeric(15, 2), nullable=False),
        sa.Column("savings_immediate", sa.Numeric(15, 2), nullable=True, server_default="0"),
        sa.Column("savings_30_day", sa.Numeric(15, 2), nullable=True, server_default="0"),
        sa.Column("savings_annual", sa.Numeric(15, 2), nullable=True, server_default="0"),
        sa.Column("details", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # -- Permissions --
    conn = op.get_bind()
    for resource, action, description in PERMISSIONS:
        pid = _perm_id(resource, action)
        exists = conn.execute(
            sa.text("SELECT 1 FROM permissions WHERE id = :id"), {"id": pid}
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO permissions (id, resource, action, description) "
                    "VALUES (:id, :resource, :action, :description)"
                ),
                {"id": pid, "resource": resource, "action": action, "description": description},
            )

    # -- Role-permission assignments --
    for role_id, perms in ROLE_PERMS.items():
        for resource, action in perms:
            pid = _perm_id(resource, action)
            exists = conn.execute(
                sa.text("SELECT 1 FROM role_permissions WHERE role_id = :rid AND permission_id = :pid"),
                {"rid": role_id, "pid": pid},
            ).fetchone()
            if not exists:
                conn.execute(
                    sa.text("INSERT INTO role_permissions (role_id, permission_id) VALUES (:rid, :pid)"),
                    {"rid": role_id, "pid": pid},
                )


def downgrade() -> None:
    op.drop_table("savings_summary_items")
    op.drop_table("savings_summaries")

    conn = op.get_bind()
    for resource, action, _ in PERMISSIONS:
        pid = _perm_id(resource, action)
        conn.execute(sa.text("DELETE FROM role_permissions WHERE permission_id = :pid"), {"pid": pid})
        conn.execute(sa.text("DELETE FROM permissions WHERE id = :pid"), {"pid": pid})
