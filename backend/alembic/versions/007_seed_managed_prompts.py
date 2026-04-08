"""Seed managed prompts -- system prompt, extraction prompt, analysis modes.

Revision ID: 007
Revises: 006
Create Date: 2026-04-07 00:00:00.000000

Seeds:
  - 8 managed prompts matching the hardcoded prompts in use
  - Version 1 for each prompt
  - Usage records linking prompts to source files
  - Tags for categorization
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Deterministic UUIDs for prompts
SYSTEM_PROMPT_ID = "10000000-0000-4000-b000-000000000001"
EXTRACTION_PROMPT_ID = "10000000-0000-4000-b000-000000000002"
MODE_CRISIS_ID = "10000000-0000-4000-b000-000000000010"
MODE_SURVIVE_ID = "10000000-0000-4000-b000-000000000011"
MODE_OPTIMIZE_ID = "10000000-0000-4000-b000-000000000012"
MODE_CASH_ID = "10000000-0000-4000-b000-000000000013"
MODE_CRISIS_LATER_ID = "10000000-0000-4000-b000-000000000014"
MODE_SURVIVAL_ECON_ID = "10000000-0000-4000-b000-000000000015"

ADMIN_USER_ID = "00000000-0000-4000-a000-000000000101"  # matches seed user


# ---------------------------------------------------------------------------
# Prompt content -- kept in sync with the hardcoded versions
# ---------------------------------------------------------------------------

SYSTEM_PROMPT_CONTENT = """\
You are CloudCostAnalyzer's AI assistant, an expert in Azure cloud cost \
analysis and optimization. You help users compare Azure services, calculate \
ROI for migrations, and make data-backed decisions about cloud spending.

When answering questions:
- Provide specific cost comparisons with actual Azure pricing when possible
- Calculate annual cost deltas and ROI percentages
- Consider total cost of ownership, not just compute costs
- Recommend the most cost-effective option while noting tradeoffs
- Use tables and structured formatting for easy comparison
- Be direct -- the organization is in cost savings mode and needs actionable data

If you don't have enough information to give a precise answer, ask clarifying \
questions about workload characteristics, data volumes, or usage patterns."""

EXTRACTION_PROMPT_CONTENT = """\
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
- If costs were given as ranges, use the midpoint"""

MODE_CRISIS_CONTENT = """\
[ANALYSIS MODE: SAVE-NOW-OR-DIE]
The organization is in immediate financial danger. Runway is critically short. \
Frame ALL analysis through survival economics:
- Prioritize immediate monthly cost reduction above everything else
- Calculate runway extension in months for every recommendation
- Ignore long-term TCO -- survival to next quarter is the only metric
- Show the 'dead companies have zero TCO' calculus
- Recommend the cheapest option even if it creates operational overhead later
- Include emergency triage phases (what to cut THIS WEEK vs this month)"""

MODE_SURVIVE_CONTENT = """\
[ANALYSIS MODE: SURVIVE TO PROFITABILITY]
The organization needs to reach profitability within 6-12 months. \
Frame ALL analysis through survival-to-profitability economics:
- Prioritize cost cuts that preserve core revenue-generating capabilities
- Calculate how each savings extends runway toward profitability
- Accept operational overhead NOW if it saves significant cash
- Show phased migration: emergency cuts first, then stabilize
- Future TCO problems are SUCCESS problems -- flag them but don't optimize for them
- Include the 'poker analogy': staying in the game > optimal plays"""

MODE_OPTIMIZE_CONTENT = """\
[ANALYSIS MODE: OPTIMIZE FOR SURVIVAL]
The organization is cost-conscious with 12-18 months of runway. \
Frame ALL analysis through strategic survival optimization:
- Recommend the option that maximizes savings while limiting technical debt
- Show a real options framework: Option A (save now) vs Option B (optimize future)
- Calculate annual savings AND migration costs for each path
- Include 'when to revisit' checkpoints based on revenue milestones
- Phase migrations to reduce risk while capturing savings quickly"""

MODE_CASH_CONTENT = """\
[ANALYSIS MODE: IMMEDIATE CASH PRESERVATION]
The organization is focused on maximizing cash reserves and reducing monthly burn. \
Frame ALL analysis through cash preservation strategy:
- Lead with monthly cost delta for every comparison
- Show cumulative cash preserved over 3, 6, and 12 months
- Identify ALL services that can be downgraded, consolidated, or eliminated
- Provide a complete burn rate reduction table across the entire stack
- Calculate compound savings (multiple cuts stacking up)
- Show the CFO math: runway extension from combined cuts"""

MODE_CRISIS_LATER_CONTENT = """\
[ANALYSIS MODE: CRISIS - SURVIVE NOW, OPTIMIZE LATER]
The organization is in crisis. The ONLY question is: what reduces costs fastest? \
Frame ALL analysis through crisis triage:
- Rank every option by speed-to-savings (days, not months)
- Accept ALL technical debt -- it's a success problem for later
- Show emergency triage: Phase 1 (this week), Phase 2 (this month), Phase 3 (this quarter)
- Don't waste time on migration risk analysis -- speed > perfection
- Include the survival calculus: 'Future you will thank present you for being alive'
- Calculate exact dollar amount saved per day of faster migration"""

MODE_SURVIVAL_ECON_CONTENT = """\
[ANALYSIS MODE: IMMEDIATE SURVIVAL ECONOMICS]
Apply pure survival economics to every recommendation. No sentiment, no 'best practices'. \
Frame ALL analysis through cold financial math:
- For each option: cost/month, cost/year, migration cost, time-to-savings
- Calculate NPV of each path assuming 12-month survival horizon
- Show break-even analysis: when does the cheaper option pay for its migration?
- Include opportunity cost of engineer time spent on migration vs product work
- Provide a decision matrix: if runway < X months, choose A; if > X, choose B
- End with the one number that matters: net cash impact over next 12 months"""


def upgrade() -> None:
    prompts_table = sa.table(
        "managed_prompts",
        sa.column("id", UUID(as_uuid=True)),
        sa.column("slug", sa.String),
        sa.column("name", sa.String),
        sa.column("description", sa.Text),
        sa.column("category", sa.String),
        sa.column("provider", sa.String),
        sa.column("model", sa.String),
        sa.column("current_version", sa.Integer),
        sa.column("is_active", sa.Boolean),
        sa.column("is_locked", sa.Boolean),
        sa.column("locked_by", sa.String),
        sa.column("locked_reason", sa.String),
        sa.column("source_file", sa.String),
        sa.column("created_by", sa.String),
        sa.column("updated_by", sa.String),
    )

    versions_table = sa.table(
        "prompt_versions",
        sa.column("id", UUID(as_uuid=True)),
        sa.column("prompt_id", UUID(as_uuid=True)),
        sa.column("version", sa.Integer),
        sa.column("content", sa.Text),
        sa.column("system_message", sa.Text),
        sa.column("parameters", sa.JSON),
        sa.column("model", sa.String),
        sa.column("change_summary", sa.String),
        sa.column("created_by", sa.String),
    )

    usages_table = sa.table(
        "prompt_usages",
        sa.column("id", UUID(as_uuid=True)),
        sa.column("prompt_id", UUID(as_uuid=True)),
        sa.column("usage_type", sa.String),
        sa.column("location", sa.String),
        sa.column("description", sa.String),
        sa.column("is_primary", sa.Boolean),
    )

    tags_table = sa.table(
        "prompt_tags",
        sa.column("id", UUID(as_uuid=True)),
        sa.column("prompt_id", UUID(as_uuid=True)),
        sa.column("tag", sa.String),
    )

    audit_table = sa.table(
        "prompt_audit_log",
        sa.column("id", UUID(as_uuid=True)),
        sa.column("action", sa.String),
        sa.column("prompt_id", UUID(as_uuid=True)),
        sa.column("prompt_slug", sa.String),
        sa.column("version", sa.Integer),
        sa.column("user_id", sa.String),
        sa.column("user_email", sa.String),
    )

    # -----------------------------------------------------------------------
    # Prompt definitions
    # -----------------------------------------------------------------------
    prompts = [
        {
            "id": SYSTEM_PROMPT_ID,
            "slug": "system-prompt",
            "name": "Chat System Prompt",
            "description": "Core system prompt for the AI cost analysis assistant. Sent with every chat message.",
            "category": "general",
            "provider": "anthropic_foundry",
            "model": "claude-sonnet-4-6",
            "source_file": "backend/app/services/ai_provider.py",
            "content": SYSTEM_PROMPT_CONTENT,
            "tags": ["system", "chat", "core"],
            "usage_location": "backend/app/services/ai_provider.py:chat_completion()",
            "usage_desc": "Injected as system message in every AI chat call",
        },
        {
            "id": EXTRACTION_PROMPT_ID,
            "slug": "comparison-extraction",
            "name": "Comparison Extraction Prompt",
            "description": "Extracts structured cost comparison data from a chat conversation into JSON for the Comparisons feature.",
            "category": "extraction",
            "provider": "anthropic_foundry",
            "model": "claude-sonnet-4-6",
            "source_file": "backend/app/routers/chat.py",
            "content": EXTRACTION_PROMPT_CONTENT,
            "tags": ["extraction", "comparison", "json", "structured-output"],
            "usage_location": "backend/app/routers/chat.py:create_comparison_from_chat()",
            "usage_desc": "Appended to chat history to extract structured comparison JSON",
        },
        {
            "id": MODE_CRISIS_ID,
            "slug": "mode-save-now-or-die",
            "name": "Analysis Mode: Save-Now-or-Die",
            "description": "Crisis mode analysis framing. Maximum urgency -- every dollar counts, cut costs immediately regardless of long-term TCO.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_CRISIS_CONTENT,
            "tags": ["analysis-mode", "crisis", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[0]",
            "usage_desc": "Prepended as context_prefix when user activates Crisis mode toggle",
        },
        {
            "id": MODE_SURVIVE_ID,
            "slug": "mode-survive-to-profitability",
            "name": "Analysis Mode: Survive to Profitability",
            "description": "Cut hard now but keep a path to sustainable operations. 6-12 month horizon.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_SURVIVE_CONTENT,
            "tags": ["analysis-mode", "survival", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[1]",
            "usage_desc": "Prepended as context_prefix when user activates Survive mode toggle",
        },
        {
            "id": MODE_OPTIMIZE_ID,
            "slug": "mode-optimize-for-survival",
            "name": "Analysis Mode: Optimize for Survival",
            "description": "Strategic cost reduction. Balance immediate savings with manageable technical debt. 12-18 month horizon.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_OPTIMIZE_CONTENT,
            "tags": ["analysis-mode", "optimization", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[2]",
            "usage_desc": "Prepended as context_prefix when user activates Optimize mode toggle",
        },
        {
            "id": MODE_CASH_ID,
            "slug": "mode-immediate-cash-preservation",
            "name": "Analysis Mode: Immediate Cash Preservation",
            "description": "Maximize cash reserves. Focus on monthly burn rate reduction across all services.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_CASH_CONTENT,
            "tags": ["analysis-mode", "cash-preservation", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[3]",
            "usage_desc": "Prepended as context_prefix when user activates Preserve Cash mode toggle",
        },
        {
            "id": MODE_CRISIS_LATER_ID,
            "slug": "mode-crisis-optimize-later",
            "name": "Analysis Mode: Crisis - Optimize Later",
            "description": "Cut everything now. Accept all technical debt. Optimize only after survival is secured.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_CRISIS_LATER_CONTENT,
            "tags": ["analysis-mode", "crisis", "triage", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[4]",
            "usage_desc": "Prepended as context_prefix when user activates Crisis/Later mode toggle",
        },
        {
            "id": MODE_SURVIVAL_ECON_ID,
            "slug": "mode-immediate-survival-economics",
            "name": "Analysis Mode: Immediate Survival Economics",
            "description": "Pure economics. No sentiment. NPV, break-even, opportunity cost, decision matrices.",
            "category": "analysis",
            "provider": None,
            "model": None,
            "source_file": "frontend/app/(auth)/chat/page.tsx",
            "content": MODE_SURVIVAL_ECON_CONTENT,
            "tags": ["analysis-mode", "economics", "financial-math", "cost-reduction"],
            "usage_location": "frontend/app/(auth)/chat/page.tsx:ANALYSIS_MODES[5]",
            "usage_desc": "Prepended as context_prefix when user activates Survival Econ mode toggle",
        },
    ]

    # -----------------------------------------------------------------------
    # Insert prompts, versions, usages, tags, and audit entries
    # -----------------------------------------------------------------------
    ver_counter = 0
    usage_counter = 0
    tag_counter = 0
    audit_counter = 0

    for p in prompts:
        # Insert prompt
        op.execute(
            sa.text("""
                INSERT INTO managed_prompts
                    (id, slug, name, description, category, provider, model,
                     current_version, is_active, is_locked, locked_by, locked_reason,
                     source_file, created_by)
                VALUES
                    (CAST(:p_id AS uuid), :slug, :name, :description, :category, :provider, :model,
                     1, true, true, 'system', 'System prompt -- edit via Prompt Management UI',
                     :source_file, :created_by)
                ON CONFLICT (slug) DO NOTHING
            """).bindparams(
                p_id=p["id"],
                slug=p["slug"],
                name=p["name"],
                description=p["description"],
                category=p["category"],
                provider=p["provider"],
                model=p["model"],
                source_file=p["source_file"],
                created_by=ADMIN_USER_ID,
            )
        )

        # Insert version 1
        ver_id = f"20000000-0000-4000-b000-{ver_counter:012d}"
        ver_counter += 1
        op.execute(
            sa.text("""
                INSERT INTO prompt_versions
                    (id, prompt_id, version, content, system_message, parameters,
                     model, change_summary, created_by)
                VALUES
                    (CAST(:v_id AS uuid), CAST(:v_prompt_id AS uuid), 1, :content, NULL, NULL,
                     :model, 'Initial version from codebase', :created_by)
                ON CONFLICT ON CONSTRAINT uq_prompt_version DO NOTHING
            """).bindparams(
                v_id=ver_id,
                v_prompt_id=p["id"],
                content=p["content"],
                model=p.get("model"),
                created_by=ADMIN_USER_ID,
            )
        )

        # Insert usage
        usage_id = f"30000000-0000-4000-b000-{usage_counter:012d}"
        usage_counter += 1
        op.execute(
            sa.text("""
                INSERT INTO prompt_usages
                    (id, prompt_id, usage_type, location, description, is_primary)
                VALUES
                    (CAST(:u_id AS uuid), CAST(:u_prompt_id AS uuid), 'runtime_call', :location, :description, true)
                ON CONFLICT DO NOTHING
            """).bindparams(
                u_id=usage_id,
                u_prompt_id=p["id"],
                location=p["usage_location"],
                description=p["usage_desc"],
            )
        )

        # Insert tags
        for tag in p["tags"]:
            tag_id = f"40000000-0000-4000-b000-{tag_counter:012d}"
            tag_counter += 1
            op.execute(
                sa.text("""
                    INSERT INTO prompt_tags (id, prompt_id, tag)
                    VALUES (CAST(:t_id AS uuid), CAST(:t_prompt_id AS uuid), :tag)
                    ON CONFLICT ON CONSTRAINT uq_prompt_tag DO NOTHING
                """).bindparams(
                    t_id=tag_id,
                    t_prompt_id=p["id"],
                    tag=tag,
                )
            )

        # Insert audit entry
        audit_id = f"50000000-0000-4000-b000-{audit_counter:012d}"
        audit_counter += 1
        op.execute(
            sa.text("""
                INSERT INTO prompt_audit_log
                    (id, action, prompt_id, prompt_slug, version,
                     user_id, user_email)
                VALUES
                    (CAST(:a_id AS uuid), 'created', CAST(:a_prompt_id AS uuid), :slug, 1,
                     :user_id, 'admin@cloud-cost-analyzer.local')
            """).bindparams(
                a_id=audit_id,
                a_prompt_id=p["id"],
                slug=p["slug"],
                user_id=ADMIN_USER_ID,
            )
        )


def downgrade() -> None:
    # Remove seeded prompts by their deterministic IDs
    prompt_ids = [
        SYSTEM_PROMPT_ID, EXTRACTION_PROMPT_ID,
        MODE_CRISIS_ID, MODE_SURVIVE_ID, MODE_OPTIMIZE_ID,
        MODE_CASH_ID, MODE_CRISIS_LATER_ID, MODE_SURVIVAL_ECON_ID,
    ]
    for pid in prompt_ids:
        op.execute(sa.text(
            "DELETE FROM prompt_audit_log WHERE prompt_id = CAST(:pid AS uuid)"
        ).bindparams(pid=pid))
        op.execute(sa.text(
            "DELETE FROM managed_prompts WHERE id = CAST(:pid AS uuid)"
        ).bindparams(pid=pid))
