import httpx

from app.config import settings


class AzureGraphClient:
    """Client for Azure Resource Graph API."""

    def __init__(self) -> None:
        self.base_url = settings.AZURE_GRAPH_API_URL

    async def get_subscriptions(self) -> list[dict]:
        """Fetch list of Azure subscriptions.

        Returns:
            List of subscription objects with id, displayName, state, etc.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/subscriptions",
                params={"api-version": "2022-12-01"},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("value", [])

    async def get_resources(self, subscription_id: str) -> list[dict]:
        """Fetch list of resources for a given subscription.

        Args:
            subscription_id: Azure subscription ID.

        Returns:
            List of resource objects with id, name, type, location, etc.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/subscriptions/{subscription_id}/resources",
                params={"api-version": "2022-12-01"},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("value", [])
