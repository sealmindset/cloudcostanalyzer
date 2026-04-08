import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class KnowledgeEntryCreate(BaseModel):
    title: str
    question: str
    answer: str
    category: str
    services_compared: list[str] | None = None
    annual_impact: Decimal | None = None


class KnowledgeEntryUpdate(BaseModel):
    title: str | None = None
    question: str | None = None
    answer: str | None = None
    category: str | None = None
    services_compared: list[str] | None = None
    annual_impact: Decimal | None = None
    is_verified: bool | None = None


class KnowledgeEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    question: str
    answer: str
    category: str
    services_compared: list[str] | None = None
    annual_impact: Decimal | None = None
    created_by_id: uuid.UUID
    created_by_name: str | None = None
    is_verified: bool
    view_count: int
    created_at: datetime
    updated_at: datetime
