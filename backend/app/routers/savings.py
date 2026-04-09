import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.savings import SavingsSummary, SavingsSummaryItem
from app.schemas.auth import UserInfo
from app.schemas.savings import SavingsSummaryItemOut, SavingsSummaryOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/savings", tags=["savings"])


def _summary_to_out(summary: SavingsSummary) -> SavingsSummaryOut:
    """Convert SavingsSummary model to SavingsSummaryOut schema."""
    return SavingsSummaryOut(
        id=summary.id,
        title=summary.title,
        description=summary.description,
        status=summary.status,
        total_immediate_savings=summary.total_immediate_savings,
        total_monthly_savings=summary.total_monthly_savings,
        total_annual_savings=summary.total_annual_savings,
        ai_analysis=summary.ai_analysis,
        recommendation=summary.recommendation,
        source_chat_session_id=summary.source_chat_session_id,
        created_by_id=summary.created_by_id,
        created_by_name=summary.created_by.display_name if summary.created_by else None,
        items=[
            SavingsSummaryItemOut(
                id=item.id,
                summary_id=item.summary_id,
                component=item.component,
                service_type=item.service_type,
                action=item.action,
                effort=item.effort,
                current_monthly_cost=item.current_monthly_cost,
                savings_monthly=item.savings_monthly,
                savings_immediate=item.savings_immediate,
                savings_30_day=item.savings_30_day,
                savings_annual=item.savings_annual,
                details=item.details,
                created_at=item.created_at,
            )
            for item in (summary.items or [])
        ],
        created_at=summary.created_at,
        updated_at=summary.updated_at,
    )


@router.get("/", response_model=list[SavingsSummaryOut])
async def list_savings(
    current_user: UserInfo = Depends(require_permission("savings", "read")),
    db: AsyncSession = Depends(get_db),
):
    """List all savings summaries."""
    stmt = (
        select(SavingsSummary)
        .options(selectinload(SavingsSummary.items), selectinload(SavingsSummary.created_by))
        .order_by(SavingsSummary.updated_at.desc())
    )
    result = await db.execute(stmt)
    summaries = result.scalars().all()
    return [_summary_to_out(s) for s in summaries]


@router.get("/{summary_id}", response_model=SavingsSummaryOut)
async def get_savings(
    summary_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("savings", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Get a savings summary with all items."""
    stmt = (
        select(SavingsSummary)
        .where(SavingsSummary.id == summary_id)
        .options(selectinload(SavingsSummary.items), selectinload(SavingsSummary.created_by))
    )
    result = await db.execute(stmt)
    summary = result.scalar_one_or_none()
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Savings summary not found"
        )
    return _summary_to_out(summary)


@router.delete("/{summary_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_savings(
    summary_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("savings", "delete")),
    db: AsyncSession = Depends(get_db),
):
    """Delete a savings summary and all its items."""
    result = await db.execute(
        select(SavingsSummary).where(SavingsSummary.id == summary_id)
    )
    summary = result.scalar_one_or_none()
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Savings summary not found"
        )
    await db.delete(summary)
    await db.commit()
