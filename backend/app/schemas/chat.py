import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChatMessageCreate(BaseModel):
    content: str
    context_prefix: str | None = None  # Mode/resource context injected before first message


class ResourceScanRequest(BaseModel):
    """Request to scan a resource (local path or GitHub URL)."""
    resource: str  # local path like "api-gateway" or GitHub URL


class ResourceScanResult(BaseModel):
    """Result of scanning a resource for cost-relevant files."""
    source: str  # "local" or "github"
    name: str
    path: str
    tree: str
    total_files: int
    total_size: int
    context: str  # formatted context string for AI injection


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    content: str
    tokens_used: int | None = None
    model_used: str | None = None
    created_at: datetime


class ChatSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None = None
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatSessionDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None = None
    messages: list[ChatMessageOut] = []
    created_at: datetime
