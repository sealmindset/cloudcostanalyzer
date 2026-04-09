"""AI provider service for Azure AI Foundry with Claude models."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator
from pathlib import Path

import anthropic
import httpx
import msal

from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are CloudCostAnalyzer's AI assistant, an expert in Azure cloud cost "
    "analysis and optimization. You help users compare Azure services, calculate "
    "ROI for migrations, and make data-backed decisions about cloud spending.\n\n"
    "When answering questions:\n"
    "- Provide specific cost comparisons with actual Azure pricing when possible\n"
    "- Calculate annual cost deltas and ROI percentages\n"
    "- Consider total cost of ownership, not just compute costs\n"
    "- Recommend the most cost-effective option while noting tradeoffs\n"
    "- Use tables and structured formatting for easy comparison\n"
    "- Be direct -- the organization is in cost savings mode and needs actionable data\n\n"
    "CITATIONS -- CRITICAL REQUIREMENT:\n"
    "Every pricing figure, cost claim, performance metric, SLA guarantee, or technical "
    "specification MUST have a citation. Use GitHub-Flavored Markdown footnote syntax:\n"
    "- Place a footnote marker after each claim: `some claim[^1]`\n"
    "- At the end of your response, include a `## Sources` section listing all footnotes\n"
    "- Each footnote must include:\n"
    "  - A descriptive title of the source\n"
    "  - The full URL to the official documentation or pricing page\n"
    "  - Example: `[^1]: [Azure Cosmos DB Pricing](https://azure.microsoft.com/pricing/details/cosmos-db/) -- Microsoft Azure official pricing page, accessed 2025`\n\n"
    "Preferred citation sources (in priority order):\n"
    "1. Azure official pricing pages (azure.microsoft.com/pricing/details/...)\n"
    "2. Azure pricing calculator (azure.microsoft.com/pricing/calculator/)\n"
    "3. Azure documentation (learn.microsoft.com/azure/...)\n"
    "4. Azure SLA pages (azure.microsoft.com/support/legal/sla/...)\n"
    "5. Microsoft Learn architecture guides\n\n"
    "If a figure is estimated or calculated (not directly from a source), mark it as "
    "such: `Estimated based on [^N] and [^M]` -- never present estimates as cited facts.\n\n"
    "If you don't have enough information to give a precise answer, ask clarifying "
    "questions about workload characteristics, data volumes, or usage patterns.\n\n"
    "AZURE ENVIRONMENT DATA -- CRITICAL:\n"
    "Messages may include a section marked [AZURE ENVIRONMENT SCAN -- LIVE DATA] ... "
    "[END AZURE ENVIRONMENT SCAN]. This contains REAL, LIVE data queried from "
    "the user's Azure tenant including:\n"
    "  - Resource inventory (names, SKUs, regions, resource groups)\n"
    "  - VM power states and sizes\n"
    "  - Azure Monitor metrics (CPU utilisation, network traffic, request counts)\n"
    "  - Last month's actual costs from Azure Cost Management\n"
    "  - Abandonment signals (deallocated VMs, low-CPU VMs)\n\n"
    "When this data is present, you MUST:\n"
    "- Answer DIRECTLY from the data -- do NOT tell the user to run CLI commands, "
    "  Resource Graph queries, or PowerShell scripts. The app already ran those queries.\n"
    "- Use the actual cost figures, metrics, and utilisation data to make recommendations\n"
    "- Identify specific resources by name for kill/cut/keep decisions\n"
    "- Calculate actual savings from the real cost data, not estimates\n"
    "- NEVER say 'I don't have access to your Azure environment' when this data is present\n"
    "- NEVER suggest the user 'run this query' or 'export this data' -- you already have it\n\n"
    "If the data section is NOT present, then you do not have live Azure access and should say so."
)

# Cached token with expiry tracking
_cached_token: str | None = None
_token_expiry: float = 0

# Azure CLI's well-known client ID (used by `az login`)
_AZ_CLI_CLIENT_ID = "04b07795-8ddb-461a-bbee-02f9e1bf7b46"
_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


def _get_token_from_msal_cache() -> str | None:
    """Read the Azure CLI MSAL token cache and silently acquire a fresh token.

    This uses the same token cache that `az login` populates, so the backend
    automatically picks up the user's Azure session without needing az CLI
    installed in the container.
    """
    # Check multiple possible cache locations
    cache_paths = [
        Path.home() / ".azure" / "msal_token_cache.json",       # mounted from host
        Path("/home/appuser/.azure/msal_token_cache.json"),      # Docker mount
    ]

    cache_path = None
    for p in cache_paths:
        if p.exists():
            cache_path = p
            break

    if not cache_path:
        logger.warning("No MSAL token cache found at %s", [str(p) for p in cache_paths])
        return None

    # Load the cache
    cache = msal.SerializableTokenCache()
    try:
        cache.deserialize(cache_path.read_text())
    except Exception as e:
        logger.warning("Could not read MSAL token cache: %s", e)
        return None

    # Find the tenant from the azureProfile
    profile_path = cache_path.parent / "azureProfile.json"
    tenant_id = None
    if profile_path.exists():
        try:
            profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
            for sub in profile.get("subscriptions", []):
                if sub.get("isDefault"):
                    tenant_id = sub.get("tenantId")
                    break
        except Exception:
            pass

    if not tenant_id:
        # Fall back to common
        tenant_id = "common"

    # Create a public client app (same as az CLI)
    app = msal.PublicClientApplication(
        client_id=_AZ_CLI_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        token_cache=cache,
    )

    # Try silent token acquisition from the cache
    accounts = app.get_accounts()
    if not accounts:
        logger.warning("No accounts found in MSAL token cache")
        return None

    result = app.acquire_token_silent(
        scopes=[_COGNITIVE_SERVICES_SCOPE],
        account=accounts[0],
    )

    if result and "access_token" in result:
        return result["access_token"]

    logger.warning("MSAL silent token acquisition failed: %s", result.get("error_description", "unknown"))
    return None


def _get_token() -> str:
    """Get a bearer token for Azure Cognitive Services.

    Priority:
    1. Static API key from config (if set)
    2. Cached token (if not expired)
    3. Fresh token from MSAL cache (auto-refresh from az login session)
    """
    global _cached_token, _token_expiry

    # 1. Static API key
    if settings.AZURE_AI_FOUNDRY_API_KEY:
        return settings.AZURE_AI_FOUNDRY_API_KEY

    # 2. Cached token (with 5-minute buffer)
    if _cached_token and time.time() < (_token_expiry - 300):
        return _cached_token

    # 3. Refresh from MSAL cache
    token = _get_token_from_msal_cache()
    if token:
        # MSAL tokens typically last 1 hour; cache for 50 minutes
        _cached_token = token
        _token_expiry = time.time() + 3000
        logger.info("Acquired fresh Azure token from MSAL cache")
        return token

    # 4. Fall back to static token even if potentially expired
    if _cached_token:
        logger.warning("Using potentially expired cached token")
        return _cached_token

    raise RuntimeError(
        "No Azure credentials available. Run 'az login' on the host, "
        "or set AZURE_AI_FOUNDRY_API_KEY in .env"
    )


# Anthropic server-side web search tool -- enables live internet lookups
# for current Azure pricing, documentation, and SLA data.
WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search"}


def _extract_text(content_blocks: list) -> str:
    """Extract all text from a multi-block response (text + tool results)."""
    parts = []
    for block in content_blocks:
        if hasattr(block, "text"):
            parts.append(block.text)
    return "\n\n".join(parts) if parts else ""


def _get_client() -> anthropic.Anthropic:
    """Create an Anthropic client configured for Azure AI Foundry.

    Azure AI Foundry expects the bearer token in the Authorization header,
    not the x-api-key header that the Anthropic SDK uses by default.
    """
    endpoint = settings.AZURE_AI_FOUNDRY_ENDPOINT
    token = _get_token()

    return anthropic.Anthropic(
        base_url=endpoint,
        api_key="unused",  # required by SDK but overridden by Authorization header
        default_headers={"Authorization": f"Bearer {token}"},
        timeout=httpx.Timeout(300.0, connect=30.0),  # 5 min total, 30s connect
    )


async def chat_completion(
    messages: list[dict[str, str]],
    model: str | None = None,
    max_tokens: int = 64000,
) -> dict:
    """Send messages to Claude via Azure AI Foundry and return the response.

    Uses streaming internally to avoid Anthropic SDK's 10-minute timeout
    limit on non-streaming calls with high max_tokens. Includes web search
    tool for live Azure pricing and documentation lookups.

    Args:
        messages: List of {"role": "user"|"assistant", "content": "..."} dicts.
        model: Model to use. Defaults to AI_MODEL_STANDARD.
        max_tokens: Maximum output tokens. Defaults to 64K.

    Returns:
        Dict with "content", "model", "input_tokens", "output_tokens".
    """
    model = model or settings.AI_MODEL_STANDARD
    client = _get_client()

    try:
        # Use streaming internally to avoid the SDK's 10-minute timeout
        # ValueError that occurs with high max_tokens on non-streaming calls.
        with client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=[WEB_SEARCH_TOOL],
        ) as stream:
            final = stream.get_final_message()

        # Response may have multiple content blocks (text + web search results)
        content = _extract_text(final.content)

        return {
            "content": content,
            "model": final.model,
            "input_tokens": final.usage.input_tokens,
            "output_tokens": final.usage.output_tokens,
        }
    except anthropic.APIConnectionError as e:
        logger.error("AI provider connection error: %s", e)
        raise RuntimeError(
            "Could not connect to the AI provider. Check AZURE_AI_FOUNDRY_ENDPOINT."
        ) from e
    except anthropic.AuthenticationError as e:
        logger.error("AI provider auth error: %s", e)
        raise RuntimeError(
            "AI provider authentication failed. Run 'az login' or check credentials."
        ) from e
    except anthropic.APIError as e:
        logger.error("AI provider API error: %s", e)
        raise RuntimeError(f"AI provider error: {e.message}") from e


async def chat_completion_stream(
    messages: list[dict[str, str]],
    model: str | None = None,
    max_tokens: int = 64000,
) -> AsyncGenerator[dict, None]:
    """Stream messages from Claude via Azure AI Foundry with web search.

    Yields dicts:
      {"type": "content_delta", "text": "..."}   -- incremental text
      {"type": "status", "text": "..."}           -- status update (e.g. web search)
      {"type": "message_complete", "content": "...", "model": "...",
       "input_tokens": N, "output_tokens": N}    -- final metadata
      {"type": "error", "error": "..."}           -- on failure
    """
    model = model or settings.AI_MODEL_STANDARD
    client = _get_client()
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[dict | None] = asyncio.Queue()

    def _run_sync_stream():
        try:
            with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                messages=messages,
                tools=[WEB_SEARCH_TOOL],
            ) as stream:
                for event in stream:
                    # Detect web search starting -- emit status to frontend
                    if event.type == "content_block_start":
                        block = event.content_block
                        if getattr(block, "type", None) == "server_tool_use":
                            tool_name = getattr(block, "name", "")
                            if tool_name == "web_search":
                                loop.call_soon_threadsafe(queue.put_nowait, {
                                    "type": "status",
                                    "text": "Searching the web for current pricing data...",
                                })
                    # Stream text deltas to the frontend
                    elif event.type == "content_block_delta":
                        delta = event.delta
                        if getattr(delta, "type", None) == "text_delta":
                            loop.call_soon_threadsafe(queue.put_nowait, {
                                "type": "content_delta",
                                "text": delta.text,
                            })

                final = stream.get_final_message()
                content = _extract_text(final.content)
                loop.call_soon_threadsafe(queue.put_nowait, {
                    "type": "message_complete",
                    "content": content,
                    "model": final.model,
                    "input_tokens": final.usage.input_tokens,
                    "output_tokens": final.usage.output_tokens,
                })
        except anthropic.APIConnectionError as e:
            logger.error("AI stream connection error: %s", e)
            loop.call_soon_threadsafe(queue.put_nowait, {
                "type": "error",
                "error": "Could not connect to the AI provider.",
            })
        except anthropic.AuthenticationError as e:
            logger.error("AI stream auth error: %s", e)
            loop.call_soon_threadsafe(queue.put_nowait, {
                "type": "error",
                "error": "AI provider authentication failed. Run 'az login' or check credentials.",
            })
        except anthropic.APIError as e:
            logger.error("AI stream API error: %s", e)
            loop.call_soon_threadsafe(queue.put_nowait, {
                "type": "error",
                "error": f"AI provider error: {e.message}",
            })
        except Exception as e:
            logger.error("AI stream unexpected error: %s", e)
            loop.call_soon_threadsafe(queue.put_nowait, {
                "type": "error",
                "error": str(e),
            })
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    loop.run_in_executor(None, _run_sync_stream)

    while True:
        item = await queue.get()
        if item is None:
            break
        yield item
