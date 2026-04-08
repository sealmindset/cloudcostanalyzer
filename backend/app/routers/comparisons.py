import json
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.comparison import Comparison, ComparisonItem
from app.schemas.auth import UserInfo
from app.schemas.comparison import (
    ComparisonCreate,
    ComparisonFromChatRequest,
    ComparisonItemCreate,
    ComparisonItemOut,
    ComparisonOut,
    ComparisonUpdate,
)
from app.services.ai_provider import chat_completion

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/comparisons", tags=["comparisons"])


def _comparison_to_out(comparison: Comparison) -> ComparisonOut:
    """Convert Comparison model to ComparisonOut schema."""
    return ComparisonOut(
        id=comparison.id,
        title=comparison.title,
        description=comparison.description,
        status=comparison.status,
        created_by_id=comparison.created_by_id,
        created_by_name=comparison.created_by.display_name if comparison.created_by else None,
        annual_savings=comparison.annual_savings,
        roi_percentage=comparison.roi_percentage,
        recommendation=comparison.recommendation,
        ai_analysis=comparison.ai_analysis,
        source_chat_session_id=comparison.source_chat_session_id,
        items=[
            ComparisonItemOut(
                id=item.id,
                comparison_id=item.comparison_id,
                service_name=item.service_name,
                service_type=item.service_type,
                sku=item.sku,
                region=item.region,
                monthly_cost=item.monthly_cost,
                annual_cost=item.annual_cost,
                specs=item.specs,
                pricing_source=item.pricing_source,
                created_at=item.created_at,
            )
            for item in (comparison.items or [])
        ],
        created_at=comparison.created_at,
        updated_at=comparison.updated_at,
    )


@router.get("/", response_model=list[ComparisonOut])
async def list_comparisons(
    current_user: UserInfo = Depends(require_permission("comparisons", "read")),
    db: AsyncSession = Depends(get_db),
):
    """List all comparisons."""
    stmt = (
        select(Comparison)
        .options(selectinload(Comparison.items), selectinload(Comparison.created_by))
        .order_by(Comparison.updated_at.desc())
    )
    result = await db.execute(stmt)
    comparisons = result.scalars().all()
    return [_comparison_to_out(c) for c in comparisons]


@router.post("/", response_model=ComparisonOut, status_code=status.HTTP_201_CREATED)
async def create_comparison(
    data: ComparisonCreate,
    current_user: UserInfo = Depends(require_permission("comparisons", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new comparison."""
    comparison = Comparison(
        title=data.title,
        description=data.description,
        status="draft",
        created_by_id=uuid.UUID(current_user.sub),
    )
    db.add(comparison)
    await db.commit()
    await db.refresh(comparison, attribute_names=["items", "created_by"])
    return _comparison_to_out(comparison)


@router.get("/{comparison_id}", response_model=ComparisonOut)
async def get_comparison(
    comparison_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("comparisons", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single comparison with its items."""
    stmt = (
        select(Comparison)
        .where(Comparison.id == comparison_id)
        .options(selectinload(Comparison.items), selectinload(Comparison.created_by))
    )
    result = await db.execute(stmt)
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found"
        )
    return _comparison_to_out(comparison)


@router.put("/{comparison_id}", response_model=ComparisonOut)
async def update_comparison(
    comparison_id: uuid.UUID,
    data: ComparisonUpdate,
    current_user: UserInfo = Depends(require_permission("comparisons", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Update a comparison."""
    stmt = (
        select(Comparison)
        .where(Comparison.id == comparison_id)
        .options(selectinload(Comparison.items), selectinload(Comparison.created_by))
    )
    result = await db.execute(stmt)
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(comparison, field, value)

    await db.commit()
    await db.refresh(comparison, attribute_names=["items", "created_by"])
    return _comparison_to_out(comparison)


@router.delete("/{comparison_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comparison(
    comparison_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("comparisons", "delete")),
    db: AsyncSession = Depends(get_db),
):
    """Delete a comparison and its items."""
    result = await db.execute(
        select(Comparison).where(Comparison.id == comparison_id)
    )
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found"
        )

    await db.delete(comparison)
    await db.commit()


@router.post(
    "/{comparison_id}/items",
    response_model=ComparisonItemOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_comparison_item(
    comparison_id: uuid.UUID,
    data: ComparisonItemCreate,
    current_user: UserInfo = Depends(require_permission("comparisons", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Add an item to a comparison."""
    result = await db.execute(
        select(Comparison).where(Comparison.id == comparison_id)
    )
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found"
        )

    item = ComparisonItem(
        comparison_id=comparison_id,
        **data.model_dump(),
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return ComparisonItemOut(
        id=item.id,
        comparison_id=item.comparison_id,
        service_name=item.service_name,
        service_type=item.service_type,
        sku=item.sku,
        region=item.region,
        monthly_cost=item.monthly_cost,
        annual_cost=item.annual_cost,
        specs=item.specs,
        pricing_source=item.pricing_source,
        created_at=item.created_at,
    )


@router.delete(
    "/{comparison_id}/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_comparison_item(
    comparison_id: uuid.UUID,
    item_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("comparisons", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Remove an item from a comparison."""
    result = await db.execute(
        select(ComparisonItem).where(
            ComparisonItem.id == item_id,
            ComparisonItem.comparison_id == comparison_id,
        )
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison item not found"
        )

    await db.delete(item)
    await db.commit()


@router.post("/{comparison_id}/analyze", response_model=ComparisonOut)
async def analyze_comparison(
    comparison_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("comparisons", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Trigger AI analysis of a comparison using Azure AI Foundry Claude."""
    stmt = (
        select(Comparison)
        .where(Comparison.id == comparison_id)
        .options(selectinload(Comparison.items), selectinload(Comparison.created_by))
    )
    result = await db.execute(stmt)
    comparison = result.scalar_one_or_none()
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found"
        )

    if not comparison.items or len(comparison.items) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least two comparison items are required for analysis",
        )

    # Build items summary for the AI
    items_text = "\n".join(
        f"- {item.service_name} ({item.service_type}): "
        f"SKU={item.sku or 'N/A'}, Region={item.region or 'N/A'}, "
        f"Monthly=${float(item.monthly_cost):,.2f}, Annual=${float(item.annual_cost):,.2f}"
        for item in comparison.items
    )

    analyze_prompt = (
        f"Analyze this Azure service cost comparison:\n\n"
        f"**{comparison.title}**\n"
        f"{comparison.description or ''}\n\n"
        f"Services being compared:\n{items_text}\n\n"
        f"Provide your response as JSON with these fields:\n"
        f"- recommendation: A 2-3 sentence executive summary of which option to choose and why\n"
        f"- annual_savings: The estimated annual dollar savings (number only)\n"
        f"- roi_percentage: The ROI percentage (number only)\n"
        f"- ai_analysis: A comprehensive markdown analysis including:\n"
        f"  - Cost comparison tables\n"
        f"  - TCO analysis (compute, storage, operations, licensing)\n"
        f"  - Migration strategy with phases and timelines\n"
        f"  - Risk assessment and tradeoffs\n"
        f"  - Survival calculus (immediate cash preservation vs long-term optimization)\n"
        f"  - Runway extension math showing monthly and annual impact\n"
        f"  - Specific actionable recommendations with dollar amounts\n"
        f"  - When to revisit this decision\n\n"
        f"Be aggressive with cost savings -- the organization is in save-now mode. "
        f"Use real Azure pricing data. Format the ai_analysis with rich markdown "
        f"(tables, code blocks, headers, bold text, bullet points).\n\n"
        f"Return ONLY valid JSON, no markdown code fences."
    )

    try:
        ai_response = await chat_completion(
            [{"role": "user", "content": analyze_prompt}],
            model=None,  # use standard model
        )
        # Parse the AI response as JSON
        response_text = ai_response["content"].strip()
        # Strip markdown code fences if present
        if response_text.startswith("```"):
            response_text = response_text.split("\n", 1)[1]
            response_text = response_text.rsplit("```", 1)[0].strip()
        parsed = json.loads(response_text)

        from decimal import Decimal

        comparison.recommendation = parsed.get("recommendation", "")
        comparison.ai_analysis = parsed.get("ai_analysis", "")
        savings_val = parsed.get("annual_savings", 0)
        roi_val = parsed.get("roi_percentage", 0)
        comparison.annual_savings = Decimal(str(round(float(savings_val), 2)))
        comparison.roi_percentage = Decimal(str(round(float(roi_val), 2)))

    except (json.JSONDecodeError, RuntimeError) as e:
        logger.error("AI analysis failed, falling back to basic calculation: %s", e)
        # Fallback to basic cost comparison
        from decimal import Decimal

        costs = [float(item.annual_cost) for item in comparison.items]
        min_cost, max_cost = min(costs), max(costs)
        savings = max_cost - min_cost
        cheapest = min(comparison.items, key=lambda i: float(i.annual_cost))
        comparison.annual_savings = Decimal(str(round(savings, 2)))
        comparison.roi_percentage = (
            Decimal(str(round((savings / max_cost) * 100, 2))) if max_cost > 0 else Decimal("0")
        )
        comparison.recommendation = (
            f"Based on cost analysis, {cheapest.service_name} offers the lowest "
            f"annual cost at ${min_cost:,.2f}, saving ${savings:,.2f}/year."
        )

    await db.commit()
    await db.refresh(comparison, attribute_names=["items", "created_by"])
    return _comparison_to_out(comparison)
