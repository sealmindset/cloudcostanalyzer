"""
Azure API endpoints -- connectivity checks and environment scanning.

Connectivity checks test access to Resource Graph, Cost Management, and
Azure Monitor APIs. Environment scan queries live Azure data for AI context.
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.middleware.permissions import require_permission
from app.schemas.auth import UserInfo
from app.services.azure_connectivity import check_all_azure_apis
from app.services.azure_environment import scan_azure_environment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/azure", tags=["azure"])


@router.get("/connectivity")
async def test_azure_connectivity(
    current_user: UserInfo = Depends(require_permission("admin.settings", "read")),
):
    """Test connectivity to Azure Resource Graph, Cost Management, and Monitor APIs.

    Returns status for each API: accessible (bool), latency (ms), error details.
    """
    results = await check_all_azure_apis()
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "apis": results,
    }


@router.get("/environment")
async def get_azure_environment(
    current_user: UserInfo = Depends(require_permission("chat", "create")),
):
    """Scan the live Azure environment for resource inventory.

    Returns structured resource data and a context string suitable
    for injection into AI chat messages.
    """
    result = await scan_azure_environment()
    return result
