import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.report import Report
from app.schemas.auth import UserInfo
from app.schemas.report import ReportCreate, ReportOut

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _report_to_out(report: Report) -> ReportOut:
    """Convert Report model to ReportOut schema."""
    return ReportOut(
        id=report.id,
        title=report.title,
        description=report.description,
        report_type=report.report_type,
        source_comparison_id=report.source_comparison_id,
        content=report.content,
        pdf_path=report.pdf_path,
        created_by_id=report.created_by_id,
        created_by_name=report.created_by.display_name if report.created_by else None,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


@router.get("/", response_model=list[ReportOut])
async def list_reports(
    current_user: UserInfo = Depends(require_permission("reports", "read")),
    db: AsyncSession = Depends(get_db),
):
    """List all reports."""
    result = await db.execute(
        select(Report).order_by(Report.updated_at.desc())
    )
    reports = result.scalars().all()
    return [_report_to_out(r) for r in reports]


@router.post("/", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def create_report(
    data: ReportCreate,
    current_user: UserInfo = Depends(require_permission("reports", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new report."""
    report = Report(
        **data.model_dump(),
        created_by_id=uuid.UUID(current_user.sub),
    )
    db.add(report)
    await db.commit()
    await db.refresh(report, attribute_names=["created_by", "source_comparison"])
    return _report_to_out(report)


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(
    report_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("reports", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single report."""
    result = await db.execute(
        select(Report).where(Report.id == report_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    return _report_to_out(report)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("reports", "delete")),
    db: AsyncSession = Depends(get_db),
):
    """Delete a report."""
    result = await db.execute(
        select(Report).where(Report.id == report_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    await db.delete(report)
    await db.commit()


@router.get("/{report_id}/pdf")
async def download_report_pdf(
    report_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("reports", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Generate and download a PDF version of the report.

    Uses reportlab to generate a basic PDF from the report content.
    """
    result = await db.execute(
        select(Report).where(Report.id == report_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    story.append(Paragraph(report.title, styles["Title"]))
    story.append(Spacer(1, 12))

    # Description
    if report.description:
        story.append(Paragraph(report.description, styles["Heading2"]))
        story.append(Spacer(1, 8))

    # Content - split by newlines for basic formatting
    for line in report.content.split("\n"):
        if line.strip():
            story.append(Paragraph(line, styles["BodyText"]))
            story.append(Spacer(1, 4))

    doc.build(story)
    buffer.seek(0)

    filename = f"{report.title.replace(' ', '_')}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
