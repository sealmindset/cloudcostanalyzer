"""Azure environment scanner -- queries live Azure APIs for resource inventory.

Used by the AI chat to inject real resource data as context so the AI
can answer questions about the user's actual Azure environment.

Collects:
  1. Resource inventory via Azure Resource Graph (names, SKUs, regions)
  2. VM power states and sizes via Resource Graph
  3. Key utilisation metrics via Azure Monitor (CPU, network, ingestion)
  4. Cost Management data (last-month spend by service)
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import msal

logger = logging.getLogger(__name__)

_ARM_BASE = "https://management.azure.com"

# --------------------------------------------------------------------------- #
# Auth helpers
# --------------------------------------------------------------------------- #

async def _get_management_token() -> str | None:
    """Get an Azure management token from the MSAL cache."""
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


async def _get_all_subscription_ids() -> list[str]:
    """Read all subscription IDs from the Azure profile."""
    for p in [
        Path.home() / ".azure" / "azureProfile.json",
        Path("/home/appuser/.azure/azureProfile.json"),
    ]:
        if p.exists():
            try:
                text = p.read_text(encoding="utf-8-sig")
                profile = json.loads(text)
                return [sub["id"] for sub in profile.get("subscriptions", []) if sub.get("id")]
            except Exception:
                pass
    return []


# --------------------------------------------------------------------------- #
# Azure API helpers
# --------------------------------------------------------------------------- #

async def _resource_graph_query(token: str, query: str) -> list[dict]:
    """Execute an Azure Resource Graph query."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{_ARM_BASE}/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json={"query": query},
        )
    if resp.status_code != 200:
        logger.warning("Resource Graph query failed: %s %s", resp.status_code, resp.text[:200])
        return []
    return resp.json().get("data", [])


async def _get_metric(
    token: str,
    resource_id: str,
    metric_name: str,
    aggregation: str = "Average",
    days: int = 30,
) -> dict | None:
    """Fetch a single Azure Monitor metric summary for a resource.

    Returns {"average": float, "max": float, "min": float} or None on failure.
    """
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    timespan = f"{start.strftime('%Y-%m-%dT%H:%M:%SZ')}/{end.strftime('%Y-%m-%dT%H:%M:%SZ')}"
    params = {
        "api-version": "2024-02-01",
        "metricnames": metric_name,
        "aggregation": aggregation,
        "timespan": timespan,
        "interval": f"P{days}D",  # single bucket for the whole period
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{_ARM_BASE}{resource_id}/providers/microsoft.insights/metrics",
                headers={"Authorization": f"Bearer {token}"},
                params=params,
            )
        if resp.status_code != 200:
            return None
        data = resp.json()
        for val in data.get("value", []):
            for ts in val.get("timeseries", []):
                for dp in ts.get("data", []):
                    result = {}
                    if aggregation == "Average" and dp.get("average") is not None:
                        result["average"] = round(dp["average"], 2)
                    if dp.get("maximum") is not None:
                        result["max"] = round(dp["maximum"], 2)
                    if dp.get("minimum") is not None:
                        result["min"] = round(dp["minimum"], 2)
                    if dp.get("total") is not None:
                        result["total"] = round(dp["total"], 2)
                    if result:
                        return result
    except Exception as e:
        logger.debug("Metric fetch failed for %s/%s: %s", resource_id, metric_name, e)
    return None


async def _get_cost_by_service(token: str, subscription_id: str) -> dict[str, float]:
    """Get last-month cost grouped by ServiceName for a subscription.

    Returns {"Service Bus": 1234.56, "Virtual Machines": 5678.90, ...}.
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{_ARM_BASE}/subscriptions/{subscription_id}/providers/Microsoft.CostManagement/query?api-version=2023-11-01",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json={
                    "type": "ActualCost",
                    "timeframe": "TheLastMonth",
                    "dataset": {
                        "aggregation": {
                            "totalCost": {"name": "Cost", "function": "Sum"},
                        },
                        "grouping": [
                            {"type": "Dimension", "name": "ServiceName"},
                        ],
                    },
                },
            )
        if resp.status_code == 200:
            rows = resp.json().get("properties", {}).get("rows", [])
            # rows: [[cost, service_name, currency], ...]
            costs: dict[str, float] = {}
            for row in rows:
                if len(row) >= 2:
                    costs[row[1]] = round(float(row[0]), 2)
            return costs
    except Exception as e:
        logger.warning("Cost query failed for sub %s: %s", subscription_id[:8], e)
    return {}


async def _get_cost_by_resource(token: str, subscription_id: str) -> dict[str, float]:
    """Get last-month cost grouped by ResourceId for a subscription.

    Returns {"/subscriptions/.../resourceId": 1234.56, ...}.
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{_ARM_BASE}/subscriptions/{subscription_id}/providers/Microsoft.CostManagement/query?api-version=2023-11-01",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json={
                    "type": "ActualCost",
                    "timeframe": "TheLastMonth",
                    "dataset": {
                        "aggregation": {
                            "totalCost": {"name": "Cost", "function": "Sum"},
                        },
                        "grouping": [
                            {"type": "Dimension", "name": "ResourceId"},
                        ],
                    },
                },
            )
        if resp.status_code == 200:
            rows = resp.json().get("properties", {}).get("rows", [])
            costs: dict[str, float] = {}
            for row in rows:
                if len(row) >= 2 and row[0] > 0:
                    # Normalise resource ID to lowercase for matching
                    costs[str(row[1]).lower()] = round(float(row[0]), 2)
            return costs
    except Exception as e:
        logger.warning("Resource cost query failed for sub %s: %s", subscription_id[:8], e)
    return {}


# --------------------------------------------------------------------------- #
# Metrics collection per resource type
# --------------------------------------------------------------------------- #

# Map resource type → list of (metric_name, aggregation, human_label)
_METRICS_BY_TYPE: dict[str, list[tuple[str, str, str]]] = {
    "microsoft.compute/virtualmachines": [
        ("Percentage CPU", "Average", "Avg CPU %"),
        ("Network In Total", "Total", "Network In (bytes, 30d)"),
        ("Network Out Total", "Total", "Network Out (bytes, 30d)"),
    ],
    "microsoft.operationalinsights/workspaces": [
        # Log Analytics doesn't have ARM metrics -- we use Resource Graph properties instead
    ],
    "microsoft.apimanagement/service": [
        ("TotalRequests", "Total", "Total Requests (30d)"),
        ("Capacity", "Average", "Avg Capacity %"),
    ],
    "microsoft.web/sites": [
        ("CpuPercentage", "Average", "Avg CPU %"),
        ("Http5xx", "Total", "5xx Errors (30d)"),
    ],
    "microsoft.sql/servers": [],
    "microsoft.cache/redis": [
        ("serverLoad", "Average", "Avg Server Load %"),
        ("connectedclients", "Average", "Avg Connected Clients"),
    ],
    "microsoft.containerservice/managedclusters": [
        ("node_cpu_usage_percentage", "Average", "Avg Node CPU %"),
    ],
}

# Max resources per type to fetch metrics for (to keep scan fast)
_METRICS_SAMPLE_LIMIT = 25


async def _fetch_metrics_for_resources(
    token: str,
    resources: list[dict],
    rtype: str,
) -> dict[str, dict[str, str]]:
    """Fetch metrics for a list of resources of the same type.

    Returns {resource_name: {"Avg CPU %": "12.5", ...}, ...}.
    """
    metric_defs = _METRICS_BY_TYPE.get(rtype, [])
    if not metric_defs:
        return {}

    results: dict[str, dict[str, str]] = {}
    sample = resources[:_METRICS_SAMPLE_LIMIT]

    # Build all metric fetch tasks
    tasks = []
    task_keys: list[tuple[str, str]] = []  # (resource_name, label)
    for r in sample:
        rid = r.get("id", "")
        name = r.get("name", "?")
        if not rid:
            continue
        for metric_name, aggregation, label in metric_defs:
            tasks.append(_get_metric(token, rid, metric_name, aggregation))
            task_keys.append((name, label))

    if not tasks:
        return results

    # Run all metric fetches in parallel
    metric_results = await asyncio.gather(*tasks, return_exceptions=True)

    for (name, label), result in zip(task_keys, metric_results):
        if isinstance(result, Exception) or result is None:
            continue
        results.setdefault(name, {})
        # Format the value nicely
        if "average" in result:
            results[name][label] = str(result["average"])
        elif "total" in result:
            total = result["total"]
            if total > 1_000_000_000:
                results[name][label] = f"{total / 1_000_000_000:.1f} GB"
            elif total > 1_000_000:
                results[name][label] = f"{total / 1_000_000:.1f} MB"
            else:
                results[name][label] = f"{total:,.0f}"

    return results


# --------------------------------------------------------------------------- #
# VM-specific enrichment via Resource Graph
# --------------------------------------------------------------------------- #

async def _get_vm_details(token: str) -> dict[str, dict]:
    """Get VM power states and sizes via Resource Graph.

    Returns {vm_name: {"powerState": "running", "vmSize": "Standard_D4s_v3"}, ...}.
    """
    query = (
        "Resources "
        "| where type == 'microsoft.compute/virtualmachines' "
        "| extend vmSize = tostring(properties.hardwareProfile.vmSize), "
        "powerState = tostring(properties.extended.instanceView.powerState.code) "
        "| project name, vmSize, powerState"
    )
    rows = await _resource_graph_query(token, query)
    result = {}
    for r in rows:
        name = r.get("name", "")
        power = r.get("powerState", "")
        # Resource Graph returns e.g. "PowerState/running" or "PowerState/deallocated"
        if "/" in power:
            power = power.split("/", 1)[1]
        result[name] = {
            "powerState": power or "unknown",
            "vmSize": r.get("vmSize", "unknown"),
        }
    return result


# --------------------------------------------------------------------------- #
# Log Analytics workspace enrichment via Resource Graph
# --------------------------------------------------------------------------- #

async def _get_workspace_details(token: str) -> dict[str, dict]:
    """Get Log Analytics workspace details (retention, SKU, capping)."""
    query = (
        "Resources "
        "| where type == 'microsoft.operationalinsights/workspaces' "
        "| extend retentionDays = toint(properties.retentionInDays), "
        "dailyCapGb = tostring(properties.workspaceCapping.dailyQuotaGb), "
        "skuName = tostring(properties.sku.name), "
        "ingestionStatus = tostring(properties.workspaceCapping.dataIngestionStatus) "
        "| project name, retentionDays, dailyCapGb, skuName, ingestionStatus"
    )
    rows = await _resource_graph_query(token, query)
    return {r.get("name", ""): r for r in rows}


# --------------------------------------------------------------------------- #
# Main scan function
# --------------------------------------------------------------------------- #

async def scan_azure_environment(resource_types: list[str] | None = None) -> dict:
    """Scan Azure environment for resource inventory, costs, and metrics.

    Returns a structured summary suitable for AI context injection.
    """
    token = await _get_management_token()
    if not token:
        return {
            "success": False,
            "error": "No Azure credentials available. Run 'az login' on the host machine.",
            "context": "",
        }

    sub_ids = await _get_all_subscription_ids()

    # Default resource types to scan -- covers all major cost-bearing Azure services
    if not resource_types:
        resource_types = [
            "microsoft.apimanagement/service",
            "microsoft.web/sites",
            "microsoft.compute/virtualmachines",
            "microsoft.sql/servers",
            "microsoft.dbforpostgresql/flexibleservers",
            "microsoft.documentdb/databaseaccounts",
            "microsoft.containerservice/managedclusters",
            "microsoft.app/containerapps",
            "microsoft.storage/storageaccounts",
            "microsoft.keyvault/vaults",
            "microsoft.network/applicationgateways",
            "microsoft.cdn/profiles",
            "microsoft.cache/redis",
            "microsoft.servicebus/namespaces",
            "microsoft.eventhub/namespaces",
            "microsoft.logic/workflows",
            "microsoft.datafactory/factories",
            "microsoft.operationalinsights/workspaces",
            "microsoft.insights/components",
            "microsoft.cognitiveservices/accounts",
            "microsoft.signalrservice/signalr",
            "microsoft.network/frontdoors",
            "microsoft.network/loadbalancers",
            "microsoft.network/publicipaddresses",
            "microsoft.network/virtualnetworkgateways",
            "microsoft.network/expressroutecircuits",
            "microsoft.network/firewallpolicies",
            "microsoft.network/azurefirewalls",
            "microsoft.dbformysql/flexibleservers",
            "microsoft.search/searchservices",
            "microsoft.media/mediaservices",
            "microsoft.purview/accounts",
            "microsoft.synapse/workspaces",
            "microsoft.databricks/workspaces",
            "microsoft.machinelearningservices/workspaces",
        ]

    # ------------------------------------------------------------------ #
    # Phase 1: Resource inventory via Resource Graph
    # ------------------------------------------------------------------ #
    type_list = ", ".join(f"'{t}'" for t in resource_types)
    query = (
        f"Resources | where type in~ ({type_list}) "
        "| project id, name, type, resourceGroup, location, subscriptionId, "
        "skuName=sku.name, "
        "resourceKind=kind, "
        "state=properties.provisioningState "
        "| order by type asc, name asc"
    )

    resources = await _resource_graph_query(token, query)

    if not resources:
        return {
            "success": True,
            "error": None,
            "resource_count": 0,
            "context": "[AZURE ENVIRONMENT SCAN -- LIVE DATA]\nNo resources found for the queried resource types.\n[END AZURE ENVIRONMENT SCAN]",
        }

    # Group by type
    by_type: dict[str, list[dict]] = {}
    for r in resources:
        rtype = r.get("type", "unknown")
        by_type.setdefault(rtype, []).append(r)

    # ------------------------------------------------------------------ #
    # Phase 2: Parallel enrichment (metrics, VM details, costs, etc.)
    # ------------------------------------------------------------------ #
    # Subscription names
    sub_query = "ResourceContainers | where type == 'microsoft.resources/subscriptions' | project subscriptionId=subscriptionId, name"

    # Build parallel tasks
    enrichment_tasks = {
        "sub_names": _resource_graph_query(token, sub_query),
    }

    # VM details
    if "microsoft.compute/virtualmachines" in by_type:
        enrichment_tasks["vm_details"] = _get_vm_details(token)

    # Log Analytics details
    if "microsoft.operationalinsights/workspaces" in by_type:
        enrichment_tasks["workspace_details"] = _get_workspace_details(token)

    # Metrics per resource type (parallel)
    metrics_types = []
    for rtype, items in by_type.items():
        if rtype in _METRICS_BY_TYPE and _METRICS_BY_TYPE[rtype]:
            enrichment_tasks[f"metrics_{rtype}"] = _fetch_metrics_for_resources(token, items, rtype)
            metrics_types.append(rtype)

    # Cost data per subscription (parallel, up to 5 subscriptions)
    unique_subs = list(set(r.get("subscriptionId", "") for r in resources if r.get("subscriptionId")))
    for sub_id in unique_subs[:5]:
        enrichment_tasks[f"cost_{sub_id}"] = _get_cost_by_service(token, sub_id)
        enrichment_tasks[f"rcost_{sub_id}"] = _get_cost_by_resource(token, sub_id)

    # Run all enrichment in parallel
    keys = list(enrichment_tasks.keys())
    results = await asyncio.gather(*enrichment_tasks.values(), return_exceptions=True)
    enrichment = {}
    for k, v in zip(keys, results):
        if isinstance(v, Exception):
            logger.warning("Enrichment task %s failed: %s", k, v)
            enrichment[k] = {} if "cost" in k or "metrics" in k or "details" in k else []
        else:
            enrichment[k] = v

    sub_names = {s.get("subscriptionId", ""): s.get("name", "unknown") for s in enrichment.get("sub_names", [])}
    vm_details: dict = enrichment.get("vm_details", {})
    workspace_details: dict = enrichment.get("workspace_details", {})

    # Merge metrics
    all_metrics: dict[str, dict[str, str]] = {}
    for rtype in metrics_types:
        all_metrics.update(enrichment.get(f"metrics_{rtype}", {}))

    # Merge costs by service across subscriptions
    total_costs_by_service: dict[str, float] = {}
    for sub_id in unique_subs[:5]:
        for svc, cost in enrichment.get(f"cost_{sub_id}", {}).items():
            total_costs_by_service[svc] = total_costs_by_service.get(svc, 0) + cost

    # Merge costs by resource across subscriptions
    costs_by_resource: dict[str, float] = {}
    for sub_id in unique_subs[:5]:
        costs_by_resource.update(enrichment.get(f"rcost_{sub_id}", {}))

    # ------------------------------------------------------------------ #
    # Phase 3: Build context string
    # ------------------------------------------------------------------ #
    lines = [
        "[AZURE ENVIRONMENT SCAN -- LIVE DATA]",
        f"Scanned at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Total resources found: {len(resources)}",
        f"Resource types: {len(by_type)}",
        f"Subscriptions: {len(unique_subs)}",
        "",
    ]

    # Friendly type names
    type_labels = {
        "microsoft.apimanagement/service": "API Management (APIM)",
        "microsoft.web/sites": "App Services / Function Apps",
        "microsoft.compute/virtualmachines": "Virtual Machines",
        "microsoft.sql/servers": "Azure SQL Servers",
        "microsoft.dbforpostgresql/flexibleservers": "PostgreSQL Flexible Servers",
        "microsoft.documentdb/databaseaccounts": "Cosmos DB Accounts",
        "microsoft.containerservice/managedclusters": "AKS Clusters",
        "microsoft.app/containerapps": "Container Apps",
        "microsoft.storage/storageaccounts": "Storage Accounts",
        "microsoft.keyvault/vaults": "Key Vaults",
        "microsoft.network/applicationgateways": "Application Gateways",
        "microsoft.cdn/profiles": "CDN / Front Door Profiles",
        "microsoft.cache/redis": "Redis Cache",
        "microsoft.servicebus/namespaces": "Service Bus Namespaces",
        "microsoft.eventhub/namespaces": "Event Hub Namespaces",
        "microsoft.logic/workflows": "Logic Apps",
        "microsoft.datafactory/factories": "Data Factory Instances",
        "microsoft.operationalinsights/workspaces": "Log Analytics Workspaces",
        "microsoft.insights/components": "Application Insights",
        "microsoft.cognitiveservices/accounts": "Cognitive Services / Azure AI",
        "microsoft.signalrservice/signalr": "SignalR Service",
        "microsoft.network/frontdoors": "Front Door (Classic)",
        "microsoft.network/loadbalancers": "Load Balancers",
        "microsoft.network/publicipaddresses": "Public IP Addresses",
        "microsoft.network/virtualnetworkgateways": "VPN / ExpressRoute Gateways",
        "microsoft.network/expressroutecircuits": "ExpressRoute Circuits",
        "microsoft.network/firewallpolicies": "Firewall Policies",
        "microsoft.network/azurefirewalls": "Azure Firewalls",
        "microsoft.dbformysql/flexibleservers": "MySQL Flexible Servers",
        "microsoft.search/searchservices": "Azure AI Search",
        "microsoft.media/mediaservices": "Media Services",
        "microsoft.purview/accounts": "Microsoft Purview",
        "microsoft.synapse/workspaces": "Synapse Analytics Workspaces",
        "microsoft.databricks/workspaces": "Databricks Workspaces",
        "microsoft.machinelearningservices/workspaces": "Azure ML Workspaces",
    }

    # -- Cost summary section --
    if total_costs_by_service:
        sorted_costs = sorted(total_costs_by_service.items(), key=lambda x: -x[1])
        lines.append("### Last Month Costs by Service (Azure Cost Management)")
        lines.append("")
        lines.append("| Service | Last Month Cost (USD) |")
        lines.append("|---------|----------------------|")
        for svc, cost in sorted_costs[:30]:
            lines.append(f"| {svc} | ${cost:,.2f} |")
        total = sum(c for _, c in sorted_costs)
        lines.append(f"| **TOTAL** | **${total:,.2f}** |")
        lines.append("")

    # -- Resource tables with enrichment --
    for rtype, items in sorted(by_type.items()):
        label = type_labels.get(rtype, rtype)
        lines.append(f"### {label} ({len(items)} instances)")
        lines.append("")

        # Determine extra columns based on type
        is_vm = rtype == "microsoft.compute/virtualmachines"
        is_workspace = rtype == "microsoft.operationalinsights/workspaces"
        has_metrics = any(r.get("name", "") in all_metrics for r in items)

        # Build header
        header = "| Name | SKU/Tier | Region | Subscription | Resource Group | Status |"
        separator = "|------|----------|--------|-------------|----------------|--------|"
        if is_vm:
            header = "| Name | VM Size | Power State | Region | Subscription | Resource Group |"
            separator = "|------|---------|-------------|--------|-------------|----------------|"
            if has_metrics:
                header += " Avg CPU % | Net In (30d) | Net Out (30d) |"
                separator += "-----------|--------------|---------------|"
        elif is_workspace:
            header = "| Name | SKU | Retention (days) | Daily Cap GB | Region | Subscription | Resource Group |"
            separator = "|------|-----|------------------|--------------|--------|-------------|----------------|"
        elif has_metrics:
            # Get metric labels for this type
            metric_labels = [m[2] for m in _METRICS_BY_TYPE.get(rtype, [])]
            for ml in metric_labels:
                header += f" {ml} |"
                separator += "------------|"

        # Add cost column
        header += " Last Month Cost |"
        separator += "-----------------|"

        lines.append(header)
        lines.append(separator)

        for r in items:
            name = r.get("name", "?")
            rid = (r.get("id") or "").lower()
            sku = r.get("skuName", "") or r.get("resourceKind", "") or "-"
            location = r.get("location", "?")
            sub = sub_names.get(r.get("subscriptionId", ""), r.get("subscriptionId", "?")[:8])
            rg = r.get("resourceGroup", "?")
            state = r.get("state", "?")
            cost = costs_by_resource.get(rid, 0)
            cost_str = f"${cost:,.2f}" if cost > 0 else "-"

            if is_vm:
                vm = vm_details.get(name, {})
                vm_size = vm.get("vmSize", sku)
                power = vm.get("powerState", "unknown")
                row = f"| {name} | {vm_size} | {power} | {location} | {sub} | {rg} |"
                if has_metrics:
                    m = all_metrics.get(name, {})
                    row += f" {m.get('Avg CPU %', '-')} | {m.get('Network In (bytes, 30d)', '-')} | {m.get('Network Out (bytes, 30d)', '-')} |"
            elif is_workspace:
                ws = workspace_details.get(name, {})
                retention = ws.get("retentionDays", "-")
                daily_cap = ws.get("dailyCapGb", "-")
                ws_sku = ws.get("skuName", sku)
                row = f"| {name} | {ws_sku} | {retention} | {daily_cap} | {location} | {sub} | {rg} |"
            else:
                row = f"| {name} | {sku} | {location} | {sub} | {rg} | {state} |"
                if has_metrics:
                    metric_labels = [m_def[2] for m_def in _METRICS_BY_TYPE.get(rtype, [])]
                    m = all_metrics.get(name, {})
                    for ml in metric_labels:
                        row += f" {m.get(ml, '-')} |"

            row += f" {cost_str} |"
            lines.append(row)
        lines.append("")

    # -- SKU summary --
    sku_counts: dict[str, dict[str, int]] = {}
    for rtype, items in by_type.items():
        label = type_labels.get(rtype, rtype)
        for r in items:
            sku = r.get("skuName", "") or r.get("resourceKind", "") or "unknown"
            sku_counts.setdefault(label, {})
            sku_counts[label][sku] = sku_counts[label].get(sku, 0) + 1

    lines.append("### SKU/Tier Summary")
    lines.append("")
    for label, skus in sorted(sku_counts.items()):
        sku_str = ", ".join(f"{count}x {sku}" for sku, count in sorted(skus.items(), key=lambda x: -x[1]))
        lines.append(f"- **{label}**: {sku_str}")
    lines.append("")

    # -- VM abandonment signals --
    if vm_details:
        deallocated = [n for n, v in vm_details.items() if v.get("powerState") in ("deallocated", "stopped")]
        if deallocated:
            lines.append("### ABANDONMENT SIGNALS: Deallocated/Stopped VMs")
            lines.append("")
            lines.append("These VMs are NOT running but may still incur storage/IP costs:")
            lines.append("")
            for vm_name in deallocated:
                lines.append(f"- **{vm_name}** (state: {vm_details[vm_name]['powerState']}, size: {vm_details[vm_name].get('vmSize', '?')})")
            lines.append("")

        # Low-CPU VMs
        low_cpu_vms = []
        for vm_name, metrics in all_metrics.items():
            cpu = metrics.get("Avg CPU %")
            if cpu and cpu != "-":
                try:
                    if float(cpu) < 5.0:
                        low_cpu_vms.append((vm_name, cpu))
                except ValueError:
                    pass
        if low_cpu_vms:
            lines.append("### ABANDONMENT SIGNALS: VMs with < 5% Average CPU (30 days)")
            lines.append("")
            for vm_name, cpu in low_cpu_vms:
                net_in = all_metrics.get(vm_name, {}).get("Network In (bytes, 30d)", "?")
                lines.append(f"- **{vm_name}**: avg CPU {cpu}%, network in: {net_in}")
            lines.append("")

    lines.append(
        "INSTRUCTIONS FOR AI: Use this REAL inventory, cost, and utilisation data to provide "
        "specific, actionable analysis. You have live Azure data -- DO NOT ask the user to run "
        "any CLI commands or queries. Answer directly from the data above. "
        "Identify idle, oversized, abandoned, or redundant resources. "
        "Cross-reference SKU tiers with the cost data to find optimisation opportunities."
    )
    lines.append("[END AZURE ENVIRONMENT SCAN]")

    context = "\n".join(lines)

    return {
        "success": True,
        "error": None,
        "resource_count": len(resources),
        "type_counts": {type_labels.get(k, k): len(v) for k, v in by_type.items()},
        "context": context,
    }
