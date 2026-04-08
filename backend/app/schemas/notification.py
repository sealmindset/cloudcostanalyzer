import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recipient_type: str
    recipient_id: uuid.UUID | None = None
    notification_type: str
    title: str
    message: str | None = None
    related_entity_type: str | None = None
    related_entity_id: uuid.UUID | None = None
    sent_by: str | None = None
    sent_at: datetime | None = None
    read_at: datetime | None = None
    status: str
    created_at: datetime


class NotificationCountOut(BaseModel):
    unread_count: int


class NotificationMarkRead(BaseModel):
    ids: list[uuid.UUID] | None = None
    mark_all_read: bool = False
