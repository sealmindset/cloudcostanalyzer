import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SavingsSummaryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    summary_id: uuid.UUID
    component: str
    service_type: str
    action: str
    effort: str
    current_monthly_cost: Decimal
    savings_monthly: Decimal
    savings_immediate: Decimal | None = None
    savings_30_day: Decimal | None = None
    savings_annual: Decimal | None = None
    details: str | None = None
    created_at: datetime


class SavingsSummaryFromChatRequest(BaseModel):
    """Request to create a savings summary from a chat session."""
    title: str | None = None


class SavingsSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None = None
    status: str
    total_immediate_savings: Decimal | None = None
    total_monthly_savings: Decimal | None = None
    total_annual_savings: Decimal | None = None
    ai_analysis: str | None = None
    recommendation: str | None = None
    source_chat_session_id: uuid.UUID | None = None
    created_by_id: uuid.UUID
    created_by_name: str | None = None
    items: list[SavingsSummaryItemOut] = []
    created_at: datetime
    updated_at: datetime
