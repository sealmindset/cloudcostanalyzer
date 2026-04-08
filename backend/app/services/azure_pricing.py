import httpx

from app.config import settings


class AzurePricingClient:
    """Client for Azure Retail Pricing API."""

    def __init__(self) -> None:
        self.base_url = settings.AZURE_PRICING_API_URL

    async def get_retail_prices(
        self,
        service_name: str,
        region: str | None = None,
        sku: str | None = None,
    ) -> list[dict]:
        """Fetch retail prices from the Azure Pricing API.

        Args:
            service_name: The Azure service name (e.g., "Virtual Machines").
            region: Azure region (e.g., "eastus").
            sku: Specific SKU name to filter by.

        Returns:
            List of pricing items with unitPrice, retailPrice, etc.
        """
        filters = [f"serviceName eq '{service_name}'"]
        if region:
            filters.append(f"armRegionName eq '{region}'")
        if sku:
            filters.append(f"skuName eq '{sku}'")

        filter_str = " and ".join(filters)
        params = {"$filter": filter_str}

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/api/retail/prices",
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("Items", [])

    async def compare_services(
        self,
        service_a: str,
        service_b: str,
        region: str = "eastus",
    ) -> dict:
        """Compare pricing for two Azure services in a given region.

        Args:
            service_a: First service name.
            service_b: Second service name.
            region: Azure region for price comparison.

        Returns:
            Dict with pricing data for both services.
        """
        prices_a = await self.get_retail_prices(service_a, region=region)
        prices_b = await self.get_retail_prices(service_b, region=region)

        return {
            "service_a": {
                "name": service_a,
                "region": region,
                "prices": prices_a,
            },
            "service_b": {
                "name": service_b,
                "region": region,
                "prices": prices_b,
            },
        }
