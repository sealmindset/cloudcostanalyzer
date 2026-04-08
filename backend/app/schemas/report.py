import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReportCreate(BaseModel):
    title: str
    description: str | None = None
    report_type: str
    source_comparison_id: uuid.UUID | None = None
    content: str


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None = None
    report_type: str
    source_comparison_id: uuid.UUID | None = None
    content: str
    pdf_path: str | None = None
    created_by_id: uuid.UUID
    created_by_name: str | None = None
    created_at: datetime
    updated_at: datetime
