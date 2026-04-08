"""Add ai_analysis and source_chat_session_id to comparisons.

Revision ID: 006
Revises: 005
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "006"
down_revision = "005"


def upgrade() -> None:
    op.add_column(
        "comparisons",
        sa.Column("ai_analysis", sa.Text(), nullable=True),
    )
    op.add_column(
        "comparisons",
        sa.Column(
            "source_chat_session_id",
            UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("comparisons", "source_chat_session_id")
    op.drop_column("comparisons", "ai_analysis")
