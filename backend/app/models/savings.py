import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class SavingsSummary(Base):
    __tablename__ = "savings_summaries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="draft"
    )
    total_immediate_savings: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    total_monthly_savings: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    total_annual_savings: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2), nullable=True
    )
    ai_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_chat_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    created_by = relationship("User", lazy="selectin")
    items = relationship(
        "SavingsSummaryItem", back_populates="summary", cascade="all, delete-orphan"
    )


class SavingsSummaryItem(Base):
    __tablename__ = "savings_summary_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    summary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("savings_summaries.id", ondelete="CASCADE"),
        nullable=False,
    )
    component: Mapped[str] = mapped_column(String(255), nullable=False)
    service_type: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    effort: Mapped[str] = mapped_column(String(20), nullable=False)
    current_monthly_cost: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    savings_monthly: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    savings_immediate: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    savings_30_day: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    savings_annual: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    summary = relationship("SavingsSummary", back_populates="items")
