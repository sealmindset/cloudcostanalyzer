import json
import logging
import os
import uuid
from decimal import Decimal

from app.config import settings

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.permissions import require_permission
from app.models.chat import ChatMessage, ChatSession
from app.models.comparison import Comparison, ComparisonItem
from app.schemas.auth import UserInfo
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageOut,
    ChatSessionDetail,
    ChatSessionOut,
    ResourceScanRequest,
    ResourceScanResult,
)
from app.schemas.comparison import ComparisonFromChatRequest, ComparisonOut
from app.services.ai_provider import chat_completion, chat_completion_stream
from app.services.resource_scanner import (
    format_resource_context,
    scan_github_repo,
    scan_local_path,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/sessions", response_model=list[ChatSessionOut])
async def list_sessions(
    current_user: UserInfo = Depends(require_permission("chat", "read")),
    db: AsyncSession = Depends(get_db),
):
    """List the current user's chat sessions with message counts."""
    user_id = uuid.UUID(current_user.sub)

    # Subquery for message count
    msg_count = (
        select(
            ChatMessage.session_id,
            func.count(ChatMessage.id).label("message_count"),
        )
        .group_by(ChatMessage.session_id)
        .subquery()
    )

    stmt = (
        select(ChatSession, msg_count.c.message_count)
        .outerjoin(msg_count, ChatSession.id == msg_count.c.session_id)
        .where(ChatSession.user_id == user_id)
        .order_by(ChatSession.updated_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    return [
        ChatSessionOut(
            id=session.id,
            title=session.title,
            message_count=count or 0,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
        for session, count in rows
    ]


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    current_user: UserInfo = Depends(require_permission("chat", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new chat session."""
    session = ChatSession(
        user_id=uuid.UUID(current_user.sub),
        title=None,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return ChatSessionOut(
        id=session.id,
        title=session.title,
        message_count=0,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
async def get_session(
    session_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("chat", "read")),
    db: AsyncSession = Depends(get_db),
):
    """Get a chat session with all its messages."""
    user_id = uuid.UUID(current_user.sub)
    stmt = (
        select(ChatSession)
        .where(ChatSession.id == session_id, ChatSession.user_id == user_id)
        .options(selectinload(ChatSession.messages))
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found"
        )

    return ChatSessionDetail(
        id=session.id,
        title=session.title,
        messages=[
            ChatMessageOut(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                tokens_used=msg.tokens_used,
                model_used=msg.model_used,
                created_at=msg.created_at,
            )
            for msg in session.messages
        ],
        created_at=session.created_at,
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: uuid.UUID,
    current_user: UserInfo = Depends(require_permission("chat", "delete")),
    db: AsyncSession = Depends(get_db),
):
    """Delete a chat session and all its messages."""
    user_id = uuid.UUID(current_user.sub)
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found"
        )

    await db.delete(session)
    await db.commit()


@router.post("/resources/scan", response_model=ResourceScanResult)
async def scan_resource(
    data: ResourceScanRequest,
    current_user: UserInfo = Depends(require_permission("chat", "create")),
):
    """Scan a local repo or GitHub repo for cost-relevant infrastructure files.

    Accepts:
    - Local path: "api-gateway" (relative to workspace mount)
    - GitHub URL: "https://github.com/org/repo" or "org/repo"
    """
    resource = data.resource.strip()

    try:
        # Determine if this is a GitHub URL or local path
        is_github = (
            resource.startswith("https://github.com")
            or resource.startswith("http://github.com")
            or resource.startswith("github.com/")
            or (
                "/" in resource
                and not resource.startswith(".")
                and not resource.startswith("/")
                and len(resource.split("/")) == 2
                and not os.path.exists(
                    os.path.join(settings.WORKSPACE_MOUNT_PATH, resource)
                )
            )
        )

        if is_github:
            result = await scan_github_repo(resource)
        else:
            result = await scan_local_path(resource)

        context = format_resource_context(result)

        return ResourceScanResult(
            source=result["source"],
            name=result["name"],
            path=result["path"],
            tree=result["tree"],
            total_files=result["total_files"],
            total_size=result["total_size"],
            context=context,
        )

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
    except Exception as e:
        logger.error("Resource scan failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to scan resource: {e}",
        )


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: uuid.UUID,
    data: ChatMessageCreate,
    stream: bool = Query(False),
    current_user: UserInfo = Depends(require_permission("chat", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Send a message and get an AI response.

    Pass ?stream=true for Server-Sent Events streaming (typewriter effect).
    Default returns the complete assistant message as JSON.
    """
    user_id = uuid.UUID(current_user.sub)
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found"
        )

    # Build conversation history BEFORE adding the new message
    history_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
    )
    history_result = await db.execute(history_stmt)
    history = history_result.scalars().all()

    ai_messages = [{"role": msg.role, "content": msg.content} for msg in history]

    # Build the AI message: prefix (modes/resources) + user content
    ai_content = data.content
    if data.context_prefix:
        ai_content = data.context_prefix + data.content

    ai_messages.append({"role": "user", "content": ai_content})

    # Save the CLEAN user message (no prefix) for display
    user_message = ChatMessage(
        session_id=session_id,
        role="user",
        content=data.content,
    )
    db.add(user_message)

    # Auto-generate title from the clean message
    if session.title is None:
        session.title = data.content[:100] + ("..." if len(data.content) > 100 else "")

    if stream:
        # Commit user message NOW so it persists even if streaming fails
        await db.commit()

        async def event_generator():
            full_content = ""
            tokens_used = 0
            model_used = ""
            chunk_count = 0
            try:
                async for chunk in chat_completion_stream(ai_messages):
                    if chunk["type"] == "content_delta":
                        full_content += chunk["text"]
                        chunk_count += 1
                        yield f"data: {json.dumps({'type': 'delta', 'text': chunk['text']})}\n\n"
                    elif chunk["type"] == "message_complete":
                        tokens_used = chunk["input_tokens"] + chunk["output_tokens"]
                        model_used = chunk["model"]
                        logger.info("Stream complete: %d chunks, %d tokens", chunk_count, tokens_used)
                    elif chunk["type"] == "error":
                        logger.error("AI stream error event: %s", chunk["error"])
                        yield f"data: {json.dumps({'type': 'error', 'error': chunk['error']})}\n\n"
                        return
            except Exception as e:
                logger.error("Stream generator error: %s", e, exc_info=True)
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
                return

            # Save assistant message to DB
            try:
                assistant_message = ChatMessage(
                    session_id=session_id,
                    role="assistant",
                    content=full_content,
                    tokens_used=tokens_used,
                    model_used=model_used,
                )
                db.add(assistant_message)
                await db.commit()
                await db.refresh(assistant_message)

                msg_out = ChatMessageOut(
                    id=assistant_message.id,
                    role=assistant_message.role,
                    content=assistant_message.content,
                    tokens_used=assistant_message.tokens_used,
                    model_used=assistant_message.model_used,
                    created_at=assistant_message.created_at,
                )
                yield f"data: {json.dumps({'type': 'done', 'message': json.loads(msg_out.model_dump_json())})}\n\n"
            except Exception as e:
                logger.error("Failed to save streamed message: %s", e, exc_info=True)
                yield f"data: {json.dumps({'type': 'error', 'error': 'Failed to save message'})}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # --- Non-streaming fallback ---
    try:
        ai_response = await chat_completion(ai_messages)
        assistant_content = ai_response["content"]
        tokens_used = ai_response["input_tokens"] + ai_response["output_tokens"]
        model_used = ai_response["model"]
    except RuntimeError as e:
        logger.error("AI provider error: %s", e)
        assistant_content = (
            "I'm sorry, I couldn't connect to the AI service right now. "
            "Please check that the Azure AI Foundry endpoint is configured "
            "and credentials are valid.\n\n"
            f"Error: {e}"
        )
        tokens_used = 0
        model_used = "error"

    assistant_message = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=assistant_content,
        tokens_used=tokens_used,
        model_used=model_used,
    )
    db.add(assistant_message)

    await db.commit()
    await db.refresh(assistant_message)

    return ChatMessageOut(
        id=assistant_message.id,
        role=assistant_message.role,
        content=assistant_message.content,
        tokens_used=assistant_message.tokens_used,
        model_used=assistant_message.model_used,
        created_at=assistant_message.created_at,
    )


EXTRACT_COMPARISON_PROMPT = """\
You are a structured data extractor. Analyze the entire conversation above \
and extract a formal Azure service cost comparison.

Return ONLY valid JSON (no markdown fences) with this exact structure:
{
  "title": "Short comparison title (e.g. 'Cosmos DB vs ACA Container PostgreSQL')",
  "description": "One-paragraph summary of what is being compared and why",
  "recommendation": "2-3 sentence executive summary: which option to choose and why",
  "annual_savings": 51000,
  "roi_percentage": 75.0,
  "items": [
    {
      "service_name": "Azure Cosmos DB",
      "service_type": "Database",
      "sku": "Provisioned 400 RU/s",
      "region": "eastus2",
      "monthly_cost": 8000.00,
      "annual_cost": 96000.00,
      "specs": {"vCores": null, "storage_gb": 100, "throughput": "400 RU/s"},
      "pricing_source": "azure_retail_api"
    }
  ],
  "ai_analysis": "Full markdown analysis including:\\n- Cost comparison tables\\n- TCO breakdown\\n- Migration strategy with phases\\n- Risk assessment\\n- Survival calculus (immediate savings vs long-term TCO)\\n- Runway extension math\\n- When to revisit the decision\\n\\nUse tables, headers, bold, code blocks. Be thorough."
}

Rules:
- Extract ALL services discussed, with real pricing from the conversation
- annual_savings = difference between most expensive and recommended option
- roi_percentage = (savings / current_cost) * 100
- ai_analysis should be comprehensive markdown (2000+ words) covering survival \
calculus, migration phases, runway math, and actionable recommendations
- Include at least 2 items (the services being compared)
- If monthly_cost was discussed as hourly, multiply by 730 hours/month
- If costs were given as ranges, use the midpoint
"""


@router.post(
    "/sessions/{session_id}/create-comparison",
    response_model=ComparisonOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_comparison_from_chat(
    session_id: uuid.UUID,
    data: ComparisonFromChatRequest | None = None,
    current_user: UserInfo = Depends(require_permission("comparisons", "create")),
    db: AsyncSession = Depends(get_db),
):
    """Extract a structured comparison from a chat session using AI.

    Reads the full conversation, sends it to Claude with a structured
    extraction prompt, and creates a Comparison with items, analysis,
    savings figures, and recommendation -- all pre-filled.
    """
    user_id = uuid.UUID(current_user.sub)

    # Verify session belongs to user
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found"
        )

    # Load all messages
    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
    )
    msg_result = await db.execute(msg_stmt)
    messages = msg_result.scalars().all()

    if not messages:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chat session has no messages to extract from",
        )

    # Build conversation for the AI, then append extraction instruction
    ai_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
    ai_messages.append({"role": "user", "content": EXTRACT_COMPARISON_PROMPT})

    try:
        ai_response = await chat_completion(ai_messages)
        response_text = ai_response["content"].strip()

        # Strip markdown code fences if present
        if response_text.startswith("```"):
            response_text = response_text.split("\n", 1)[1]
            response_text = response_text.rsplit("```", 1)[0].strip()

        parsed = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse AI comparison extraction: %s", e)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="AI could not extract a structured comparison from this conversation. "
            "Try asking more specific cost questions first.",
        )
    except RuntimeError as e:
        logger.error("AI provider error during comparison extraction: %s", e)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service error: {e}",
        )

    # Create the comparison
    title = (data and data.title) or parsed.get("title", session.title or "Chat Comparison")
    comparison = Comparison(
        title=title,
        description=parsed.get("description"),
        status="draft",
        created_by_id=user_id,
        annual_savings=Decimal(str(round(float(parsed.get("annual_savings", 0)), 2))),
        roi_percentage=Decimal(str(round(float(parsed.get("roi_percentage", 0)), 2))),
        recommendation=parsed.get("recommendation"),
        ai_analysis=parsed.get("ai_analysis"),
        source_chat_session_id=session_id,
    )
    db.add(comparison)
    await db.flush()  # Get comparison.id for items

    # Create comparison items
    for item_data in parsed.get("items", []):
        monthly = float(item_data.get("monthly_cost", 0))
        annual = float(item_data.get("annual_cost", monthly * 12))
        item = ComparisonItem(
            comparison_id=comparison.id,
            service_name=item_data.get("service_name", "Unknown"),
            service_type=item_data.get("service_type", "Unknown"),
            sku=item_data.get("sku"),
            region=item_data.get("region"),
            monthly_cost=Decimal(str(round(monthly, 2))),
            annual_cost=Decimal(str(round(annual, 2))),
            specs=item_data.get("specs"),
            pricing_source=item_data.get("pricing_source", "ai_analysis"),
        )
        db.add(item)

    await db.commit()
    await db.refresh(comparison, attribute_names=["items", "created_by"])

    # Return using the comparisons router helper
    from app.routers.comparisons import _comparison_to_out

    return _comparison_to_out(comparison)
