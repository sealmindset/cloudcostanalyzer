import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.chat import ChatSession
from app.models.comparison import Comparison
from app.models.knowledge import KnowledgeEntry
from app.models.report import Report
from app.schemas.auth import UserInfo

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: UserInfo = Depends(require_permission("dashboard", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Return dashboard statistics.

    Provides an overview of comparisons, savings, knowledge entries,
    active chat sessions, and recent activity.
    """
    # Total comparisons
    total_comparisons_result = await db.execute(
        select(func.count(Comparison.id))
    )
    total_comparisons = total_comparisons_result.scalar() or 0

    # Total annual savings identified
    savings_result = await db.execute(
        select(func.coalesce(func.sum(Comparison.annual_savings), 0))
    )
    total_savings = savings_result.scalar() or Decimal("0")

    # Knowledge entries count
    knowledge_result = await db.execute(
        select(func.count(KnowledgeEntry.id))
    )
    total_knowledge = knowledge_result.scalar() or 0

    # Active chat sessions (for current user)
    user_id = uuid.UUID(current_user.sub)
    chat_result = await db.execute(
        select(func.count(ChatSession.id)).where(ChatSession.user_id == user_id)
    )
    active_sessions = chat_result.scalar() or 0

    # Total reports
    reports_result = await db.execute(
        select(func.count(Report.id))
    )
    total_reports = reports_result.scalar() or 0

    # Recent comparisons
    recent_comparisons_result = await db.execute(
        select(Comparison)
        .order_by(Comparison.updated_at.desc())
        .limit(5)
    )
    recent_comparisons = [
        {
            "id": str(c.id),
            "title": c.title,
            "status": c.status,
            "annual_savings": str(c.annual_savings) if c.annual_savings else None,
            "updated_at": c.updated_at.isoformat(),
        }
        for c in recent_comparisons_result.scalars().all()
    ]

    # Recent knowledge entries
    recent_knowledge_result = await db.execute(
        select(KnowledgeEntry)
        .order_by(KnowledgeEntry.created_at.desc())
        .limit(5)
    )
    recent_knowledge = [
        {
            "id": str(k.id),
            "title": k.title,
            "category": k.category,
            "view_count": k.view_count,
            "created_at": k.created_at.isoformat(),
        }
        for k in recent_knowledge_result.scalars().all()
    ]

    return {
        "total_comparisons": total_comparisons,
        "total_savings": str(total_savings),
        "total_knowledge_entries": total_knowledge,
        "active_chat_sessions": active_sessions,
        "total_reports": total_reports,
        "recent_comparisons": recent_comparisons,
        "recent_knowledge": recent_knowledge,
    }
