import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.notification import Notification
from app.schemas.auth import UserInfo
from app.schemas.notification import (
    NotificationCountOut,
    NotificationMarkRead,
    NotificationOut,
)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


def _notification_to_out(notification: Notification) -> NotificationOut:
    """Convert Notification model to NotificationOut schema."""
    return NotificationOut(
        id=notification.id,
        recipient_type=notification.recipient_type,
        recipient_id=notification.recipient_id,
        notification_type=notification.notification_type,
        title=notification.title,
        message=notification.message,
        related_entity_type=notification.related_entity_type,
        related_entity_id=notification.related_entity_id,
        sent_by=notification.sent_by,
        sent_at=notification.sent_at,
        read_at=notification.read_at,
        status=notification.status,
        created_at=notification.created_at,
    )


@router.get("/", response_model=list[NotificationOut])
async def list_notifications(
    current_user: UserInfo = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List notifications for the current user (targeted + broadcast)."""
    user_id = uuid.UUID(current_user.sub)
    stmt = (
        select(Notification)
        .where(
            or_(
                Notification.recipient_id == user_id,
                Notification.recipient_id.is_(None),
            )
        )
        .order_by(Notification.created_at.desc())
    )
    result = await db.execute(stmt)
    notifications = result.scalars().all()
    return [_notification_to_out(n) for n in notifications]


@router.get("/count", response_model=NotificationCountOut)
async def unread_count(
    current_user: UserInfo = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get count of unread notifications for the current user."""
    user_id = uuid.UUID(current_user.sub)
    stmt = (
        select(func.count(Notification.id))
        .where(
            or_(
                Notification.recipient_id == user_id,
                Notification.recipient_id.is_(None),
            ),
            Notification.read_at.is_(None),
        )
    )
    result = await db.execute(stmt)
    count = result.scalar() or 0
    return NotificationCountOut(unread_count=count)


@router.patch("/")
async def mark_notifications_read(
    data: NotificationMarkRead,
    current_user: UserInfo = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark notifications as read by IDs or mark all as read."""
    user_id = uuid.UUID(current_user.sub)
    now = datetime.now(timezone.utc)

    if data.mark_all_read:
        stmt = (
            update(Notification)
            .where(
                or_(
                    Notification.recipient_id == user_id,
                    Notification.recipient_id.is_(None),
                ),
                Notification.read_at.is_(None),
            )
            .values(read_at=now, status="READ")
        )
        await db.execute(stmt)
    elif data.ids:
        stmt = (
            update(Notification)
            .where(
                Notification.id.in_(data.ids),
                or_(
                    Notification.recipient_id == user_id,
                    Notification.recipient_id.is_(None),
                ),
            )
            .values(read_at=now, status="READ")
        )
        await db.execute(stmt)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either 'ids' or set 'mark_all_read' to true",
        )

    await db.commit()
    return {"message": "Notifications marked as read"}
