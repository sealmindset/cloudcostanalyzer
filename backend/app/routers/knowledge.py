import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.knowledge import KnowledgeEntry
from app.schemas.auth import UserInfo
from app.schemas.knowledge import (
    KnowledgeEntryCreate,
    KnowledgeEntryOut,
    KnowledgeEntryUpdate,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


def _entry_to_out(entry: KnowledgeEntry) -> KnowledgeEntryOut:
    """Convert KnowledgeEntry model to KnowledgeEntryOut schema."""
    return KnowledgeEntryOut(
        id=entry.id,
        title=entry.title,
        question=entry.question,
        answer=entry.answer,
        category=entry.category,
        services_compared=entry.services_compared,
        annual_impact=entry.annual_impact,
        created_by_id=entry.created_by_id,
        created_by_name=entry.created_by.display_name if entry.created_by else None,
        is_verified=entry.is_verified,
        view_count=entry.view_count,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


@router.get("/", response_model=list[KnowledgeEntryOut])
async def list_knowledge_entries(
    q: str | None = Query(None, description="Search query"),
    category: str | None = Query(None, description="Filter by category"),
    current_user: UserInfo = Depends(require_permission("knowledge", "read")),
    db: AsyncSession = Depends(get_db),
):
    """List knowledge entries with optional search and category filter."""
    stmt = select(KnowledgeEntry).order_by(KnowledgeEntry.updated_at.desc())

    if q:
        search = f"%{q}%"
        stmt = stmt.where(
            or_(
                KnowledgeEntry.title.ilike(search),
                KnowledgeEntry.question.ilike(search),
                KnowledgeEntry.answer.ilike(search),
            )
        )

    if category:
        stmt = stmt.where(KnowledgeEntry.category == category)

    result = await db.execute(stmt)
    entries = result.scalars().all()
    return [_entry_to_out(e) for e in entries]


@router.post("/", response_model=KnowledgeEntryOut, status_code=status.HTTP_201_CREATED)
async def create_knowledge_entry(
    data: KnowledgeEntryCreate,
    current_user: UserInfo = Depends(require_permission("knowledge", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new knowledge entry."""
    entry = KnowledgeEntry(
        **data.model_dump(),
        created_by_id=uuid.UUID(current_user.sub),
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry, attribute_names=["created_by"])
    return _entry_to_out(entry)


@router.get("/{entry_id}", response_model=KnowledgeEntryOut)
async def get_knowledge_entry(
    entry_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("knowledge", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single knowledge entry and increment its view count."""
    result = await db.execute(
        select(KnowledgeEntry).where(KnowledgeEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge entry not found"
        )

    entry.view_count += 1
    await db.commit()
    await db.refresh(entry, attribute_names=["created_by"])
    return _entry_to_out(entry)


@router.put("/{entry_id}", response_model=KnowledgeEntryOut)
async def update_knowledge_entry(
    entry_id: uuid.UUID,
    data: KnowledgeEntryUpdate,
    current_user: UserInfo = Depends(require_permission("knowledge", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Update a knowledge entry."""
    result = await db.execute(
        select(KnowledgeEntry).where(KnowledgeEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge entry not found"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(entry, field, value)

    await db.commit()
    await db.refresh(entry, attribute_names=["created_by"])
    return _entry_to_out(entry)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge_entry(
    entry_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("knowledge", "delete")),
    db: AsyncSession = Depends(get_db),
):
    """Delete a knowledge entry."""
    result = await db.execute(
        select(KnowledgeEntry).where(KnowledgeEntry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge entry not found"
        )

    await db.delete(entry)
    await db.commit()
