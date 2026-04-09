"""Azure API connectivity probes.

Tests whether the current Azure credentials have access to:
  - Azure Resource Graph (resource inventory)
  - Azure Cost Management (spend data)
  - Azure Monitor Metrics (usage/performance data)

Each probe makes a minimal, read-only API call and reports
accessible/latency/error. These are lightweight checks, not
full data fetches.
"""

import asyncio
import logging
import time

import httpx

from app.services.ai_provider import _get_token_from_msal_cache

logger = logging.getLogger(__name__)

_ARM_BASE = "https://management.azure.com"


async def _get_azure_token() -> str | None:
    """Get an Azure management token from the MSAL cache."""
    # The AI provider caches cognitive services tokens; we need management tokens.
    # Re-use the same MSAL cache but request a different scope.
    import msal
    from pathlib import Path

    cache_paths = [
        Path.home() / ".azure" / "msal_token_cache.json",
        Path("/home/appuser/.azure/msal_token_cache.json"),
    ]

    cache_path = None
    for p in cache_paths:
        if p.exists():
            cache_path = p
            break

    if not cache_path:
        return None

    cache = msal.SerializableTokenCache()
    try:
        cache.deserialize(cache_path.read_text())
    except Exception:
        return None

    # Read tenant from Azure profile
    import json
    profile_path = cache_path.parent / "azureProfile.json"
    tenant_id = "common"
    if profile_path.exists():
        try:
            profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
            for sub in profile.get("subscriptions", []):
                if sub.get("isDefault"):
                    tenant_id = sub.get("tenantId", "common")
                    break
        except Exception:
            pass

    app = msal.PublicClientApplication(
        client_id="04b07795-8ddb-461a-bbee-02f9e1bf7b46",
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        token_cache=cache,
    )

    accounts = app.get_accounts()
    if not accounts:
        return None

    result = app.acquire_token_silent(
        scopes=["https://management.azure.com/.default"],
        account=accounts[0],
    )

    if result and "access_token" in result:
        return result["access_token"]
    return None


async def _get_subscription_id() -> str | None:
    """Read the default subscription ID from the Azure profile."""
    import json
    from pathlib import Path

    for p in [
        Path.home() / ".azure" / "azureProfile.json",
        Path("/home/appuser/.azure/azureProfile.json"),
    ]:
        if p.exists():
            try:
                # Azure CLI writes BOM-prefixed UTF-8; use utf-8-sig to handle it
                text = p.read_text(encoding="utf-8-sig")
                profile = json.loads(text)
                for sub in profile.get("subscriptions", []):
                    if sub.get("isDefault"):
                        return sub.get("id")
            except Exception:
                pass
    return None


async def _check_resource_graph(token: str) -> dict:
    """Probe Azure Resource Graph with a minimal query."""
    start = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{_ARM_BASE}/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={
                    "query": "Resources | where type == 'microsoft.apimanagement/service' | count",
                },
            )
        latency = int((time.monotonic() - start) * 1000)

        if resp.status_code == 200:
            data = resp.json()
            count = data.get("data", [{}])
            # Resource Graph returns count in data[0].Count or totalRecords
            total = data.get("totalRecords", 0)
            return {
                "name": "Azure Resource Graph",
                "description": "Resource inventory across all subscriptions",
                "accessible": True,
                "latency_ms": latency,
                "detail": f"{total} APIM instances found across subscriptions",
                "error": None,
            }
        elif resp.status_code == 403:
            return {
                "name": "Azure Resource Graph",
                "description": "Resource inventory across all subscriptions",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": "Access denied -- requires Reader role on subscriptions",
            }
        else:
            return {
                "name": "Azure Resource Graph",
                "description": "Resource inventory across all subscriptions",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
            }
    except Exception as e:
        return {
            "name": "Azure Resource Graph",
            "description": "Resource inventory across all subscriptions",
            "accessible": False,
            "latency_ms": int((time.monotonic() - start) * 1000),
            "detail": None,
            "error": str(e),
        }


async def _check_cost_management(token: str, subscription_id: str) -> dict:
    """Probe Azure Cost Management with a minimal query."""
    start = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{_ARM_BASE}/subscriptions/{subscription_id}/providers/Microsoft.CostManagement/query?api-version=2023-11-01",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={
                    "type": "ActualCost",
                    "timeframe": "MonthToDate",
                    "dataset": {
                        "aggregation": {
                            "totalCost": {"name": "Cost", "function": "Sum"},
                        },
                        "grouping": [{"type": "Dimension", "name": "ServiceName"}],
                    },
                },
            )
        latency = int((time.monotonic() - start) * 1000)

        if resp.status_code == 200:
            data = resp.json()
            rows = data.get("properties", {}).get("rows", [])
            return {
                "name": "Azure Cost Management",
                "description": "Actual cost and billing data per resource",
                "accessible": True,
                "latency_ms": latency,
                "detail": f"{len(rows)} service cost categories this month",
                "error": None,
            }
        elif resp.status_code == 403:
            return {
                "name": "Azure Cost Management",
                "description": "Actual cost and billing data per resource",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": "Access denied -- requires Cost Management Reader role",
            }
        else:
            return {
                "name": "Azure Cost Management",
                "description": "Actual cost and billing data per resource",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
            }
    except Exception as e:
        return {
            "name": "Azure Cost Management",
            "description": "Actual cost and billing data per resource",
            "accessible": False,
            "latency_ms": int((time.monotonic() - start) * 1000),
            "detail": None,
            "error": str(e),
        }


async def _check_monitor_metrics(token: str, subscription_id: str) -> dict:
    """Probe Azure Monitor by listing available metric definitions for APIM."""
    start = time.monotonic()
    try:
        # First find an APIM instance to query metrics for
        async with httpx.AsyncClient(timeout=15) as client:
            graph_resp = await client.post(
                f"{_ARM_BASE}/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={
                    "query": "Resources | where type == 'microsoft.apimanagement/service' | project id | limit 1",
                },
            )

        if graph_resp.status_code != 200:
            return {
                "name": "Azure Monitor Metrics",
                "description": "Resource usage and performance metrics",
                "accessible": False,
                "latency_ms": int((time.monotonic() - start) * 1000),
                "detail": None,
                "error": "Could not find a resource to test metrics against",
            }

        graph_data = graph_resp.json()
        resources = graph_data.get("data", [])
        if not resources:
            return {
                "name": "Azure Monitor Metrics",
                "description": "Resource usage and performance metrics",
                "accessible": True,
                "latency_ms": int((time.monotonic() - start) * 1000),
                "detail": "No APIM resources found to test metrics (API likely accessible)",
                "error": None,
            }

        resource_id = resources[0].get("id", "")

        # Now test the metrics endpoint
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{_ARM_BASE}{resource_id}/providers/Microsoft.Insights/metricDefinitions?api-version=2023-10-01",
                headers={"Authorization": f"Bearer {token}"},
            )
        latency = int((time.monotonic() - start) * 1000)

        if resp.status_code == 200:
            data = resp.json()
            metrics = data.get("value", [])
            return {
                "name": "Azure Monitor Metrics",
                "description": "Resource usage and performance metrics",
                "accessible": True,
                "latency_ms": latency,
                "detail": f"{len(metrics)} metric types available for APIM",
                "error": None,
            }
        elif resp.status_code == 403:
            return {
                "name": "Azure Monitor Metrics",
                "description": "Resource usage and performance metrics",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": "Access denied -- requires Monitoring Reader role",
            }
        else:
            return {
                "name": "Azure Monitor Metrics",
                "description": "Resource usage and performance metrics",
                "accessible": False,
                "latency_ms": latency,
                "detail": None,
                "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
            }
    except Exception as e:
        return {
            "name": "Azure Monitor Metrics",
            "description": "Resource usage and performance metrics",
            "accessible": False,
            "latency_ms": int((time.monotonic() - start) * 1000),
            "detail": None,
            "error": str(e),
        }


async def _check_azure_login() -> dict:
    """Check if Azure CLI credentials are available."""
    start = time.monotonic()
    token = await _get_azure_token()
    latency = int((time.monotonic() - start) * 1000)

    if token:
        sub_id = await _get_subscription_id()
        return {
            "name": "Azure Authentication",
            "description": "Azure CLI login session (az login)",
            "accessible": True,
            "latency_ms": latency,
            "detail": f"Subscription: {sub_id or 'unknown'}",
            "error": None,
        }
    return {
        "name": "Azure Authentication",
        "description": "Azure CLI login session (az login)",
        "accessible": False,
        "latency_ms": latency,
        "detail": None,
        "error": "No Azure credentials found -- run 'az login' on the host machine",
    }


async def check_all_azure_apis() -> list[dict]:
    """Run all Azure connectivity checks in parallel."""
    token = await _get_azure_token()
    sub_id = await _get_subscription_id()

    # Always check auth first
    auth_result = await _check_azure_login()
    results = [auth_result]

    if not token:
        # Can't test APIs without a token -- return all as inaccessible
        for name, desc, err in [
            ("Azure Resource Graph", "Resource inventory across all subscriptions", "Requires Azure authentication first"),
            ("Azure Cost Management", "Actual cost and billing data per resource", "Requires Azure authentication first"),
            ("Azure Monitor Metrics", "Resource usage and performance metrics", "Requires Azure authentication first"),
        ]:
            results.append({
                "name": name,
                "description": desc,
                "accessible": False,
                "latency_ms": 0,
                "detail": None,
                "error": err,
            })
        return results

    # Run all three API checks in parallel
    api_results = await asyncio.gather(
        _check_resource_graph(token),
        _check_cost_management(token, sub_id or ""),
        _check_monitor_metrics(token, sub_id or ""),
    )
    results.extend(api_results)

    return results
