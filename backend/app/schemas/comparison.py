import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ComparisonItemCreate(BaseModel):
    service_name: str
    service_type: str
    sku: str | None = None
    region: str | None = None
    monthly_cost: Decimal
    annual_cost: Decimal
    specs: dict | None = None
    pricing_source: str = "manual"


class ComparisonItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    comparison_id: uuid.UUID
    service_name: str
    service_type: str
    sku: str | None = None
    region: str | None = None
    monthly_cost: Decimal
    annual_cost: Decimal
    specs: dict | None = None
    pricing_source: str
    created_at: datetime


class ComparisonCreate(BaseModel):
    title: str
    description: str | None = None


class ComparisonUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    recommendation: str | None = None
    ai_analysis: str | None = None


class ComparisonFromChatRequest(BaseModel):
    """Request to create a comparison from a chat session."""
    title: str | None = None


class ComparisonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None = None
    status: str
    created_by_id: uuid.UUID
    created_by_name: str | None = None
    annual_savings: Decimal | None = None
    roi_percentage: Decimal | None = None
    recommendation: str | None = None
    ai_analysis: str | None = None
    source_chat_session_id: uuid.UUID | None = None
    items: list[ComparisonItemOut] = []
    created_at: datetime
    updated_at: datetime
