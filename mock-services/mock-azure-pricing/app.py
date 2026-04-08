"""Mock Azure Retail Prices API for local development."""

import uuid
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

app = FastAPI(title="Mock Azure Pricing API", version="1.0.0")

# ---------------------------------------------------------------------------
# Seed pricing data -- approximate real Azure pricing (East US 2, 2024-2025)
# ---------------------------------------------------------------------------

PRICING_ITEMS: list[dict] = []

_counter = 0


def _id() -> str:
    global _counter
    _counter += 1
    return f"mock-{_counter:04d}"


def _meter() -> str:
    return str(uuid.uuid4())


def _item(
    service_name: str,
    service_family: str,
    product_name: str,
    sku_name: str,
    arm_sku_name: str,
    meter_name: str,
    retail_price: float,
    unit_of_measure: str,
    region: str = "eastus2",
    location: str = "US East 2",
    tier_minimum_units: float = 0.0,
    is_primary: bool = True,
    price_type: str = "Consumption",
) -> dict:
    return {
        "currencyCode": "USD",
        "tierMinimumUnits": tier_minimum_units,
        "retailPrice": retail_price,
        "unitPrice": retail_price,
        "armRegionName": region,
        "location": location,
        "effectiveStartDate": "2024-06-01T00:00:00Z",
        "meterId": _meter(),
        "meterName": meter_name,
        "productId": _id(),
        "skuId": _id(),
        "productName": product_name,
        "skuName": sku_name,
        "serviceName": service_name,
        "serviceId": _id(),
        "serviceFamily": service_family,
        "unitOfMeasure": unit_of_measure,
        "type": price_type,
        "isPrimaryMeterRegion": is_primary,
        "armSkuName": arm_sku_name,
    }


# ---- PostgreSQL Flexible Server ----
PRICING_ITEMS += [
    _item(
        service_name="Azure Database for PostgreSQL",
        service_family="Databases",
        product_name="Azure Database for PostgreSQL Flexible Server General Purpose",
        sku_name="General Purpose",
        arm_sku_name="Standard_D2s_v3",
        meter_name="2 vCore",
        retail_price=0.1713,  # ~$125/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure Database for PostgreSQL",
        service_family="Databases",
        product_name="Azure Database for PostgreSQL Flexible Server General Purpose",
        sku_name="General Purpose",
        arm_sku_name="Standard_D4s_v3",
        meter_name="4 vCore",
        retail_price=0.3425,  # ~$250/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure Database for PostgreSQL",
        service_family="Databases",
        product_name="Azure Database for PostgreSQL Flexible Server General Purpose",
        sku_name="General Purpose",
        arm_sku_name="Standard_D8s_v3",
        meter_name="8 vCore",
        retail_price=0.6849,  # ~$500/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure Database for PostgreSQL",
        service_family="Databases",
        product_name="Azure Database for PostgreSQL Flexible Server Storage",
        sku_name="Storage",
        arm_sku_name="",
        meter_name="Storage Data Stored",
        retail_price=0.115,
        unit_of_measure="1 GB/Month",
    ),
]

# ---- Cosmos DB ----
PRICING_ITEMS += [
    _item(
        service_name="Azure Cosmos DB",
        service_family="Databases",
        product_name="Azure Cosmos DB Single Region Account - Provisioned Throughput",
        sku_name="Provisioned",
        arm_sku_name="",
        meter_name="100 RU/s",
        retail_price=0.008,  # per hour for 100 RU/s => 400 RU/s ~ $23.36/mo
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure Cosmos DB",
        service_family="Databases",
        product_name="Azure Cosmos DB Single Region Account - Storage",
        sku_name="Storage",
        arm_sku_name="",
        meter_name="Data Stored",
        retail_price=0.25,
        unit_of_measure="1 GB/Month",
    ),
    _item(
        service_name="Azure Cosmos DB",
        service_family="Databases",
        product_name="Azure Cosmos DB Multi-Region Account - Storage",
        sku_name="Multi-Region Write Storage",
        arm_sku_name="",
        meter_name="Data Stored - Multi-Region Write",
        retail_price=0.50,
        unit_of_measure="1 GB/Month",
    ),
]

# ---- Azure Container Apps ----
PRICING_ITEMS += [
    _item(
        service_name="Azure Container Apps",
        service_family="Containers",
        product_name="Azure Container Apps - Consumption",
        sku_name="Consumption",
        arm_sku_name="",
        meter_name="vCPU Duration",
        retail_price=0.000024,
        unit_of_measure="1 Second",
    ),
    _item(
        service_name="Azure Container Apps",
        service_family="Containers",
        product_name="Azure Container Apps - Consumption",
        sku_name="Consumption",
        arm_sku_name="",
        meter_name="Memory Duration",
        retail_price=0.000003,
        unit_of_measure="1 GiB Second",
    ),
    _item(
        service_name="Azure Container Apps",
        service_family="Containers",
        product_name="Azure Container Apps - Consumption",
        sku_name="Consumption",
        arm_sku_name="",
        meter_name="Requests",
        retail_price=0.40,
        unit_of_measure="1M Requests",
    ),
]

# ---- AKS ----
PRICING_ITEMS += [
    _item(
        service_name="Azure Kubernetes Service",
        service_family="Compute",
        product_name="Azure Kubernetes Service - Cluster Management",
        sku_name="Free",
        arm_sku_name="",
        meter_name="Free Cluster",
        retail_price=0.0,
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure Kubernetes Service",
        service_family="Compute",
        product_name="Azure Kubernetes Service - Cluster Management",
        sku_name="Standard",
        arm_sku_name="",
        meter_name="Standard Cluster",
        retail_price=0.10,
        unit_of_measure="1 Hour",
    ),
]

# ---- Virtual Machines (used as AKS nodes and standalone) ----
PRICING_ITEMS += [
    _item(
        service_name="Virtual Machines",
        service_family="Compute",
        product_name="Virtual Machines Dsv3 Series",
        sku_name="D2s v3",
        arm_sku_name="Standard_D2s_v3",
        meter_name="D2s v3",
        retail_price=0.096,  # ~$70/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Virtual Machines",
        service_family="Compute",
        product_name="Virtual Machines Dsv3 Series",
        sku_name="D4s v3",
        arm_sku_name="Standard_D4s_v3",
        meter_name="D4s v3",
        retail_price=0.192,  # ~$140/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Virtual Machines",
        service_family="Compute",
        product_name="Virtual Machines Bs Series",
        sku_name="B2s",
        arm_sku_name="Standard_B2s",
        meter_name="B2s",
        retail_price=0.0416,  # ~$30/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Virtual Machines",
        service_family="Compute",
        product_name="Virtual Machines Dsv5 Series",
        sku_name="D2s v5",
        arm_sku_name="Standard_D2s_v5",
        meter_name="D2s v5",
        retail_price=0.096,  # ~$70/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Virtual Machines",
        service_family="Compute",
        product_name="Virtual Machines Dsv5 Series",
        sku_name="D4s v5",
        arm_sku_name="Standard_D4s_v5",
        meter_name="D4s v5",
        retail_price=0.192,  # ~$140/month
        unit_of_measure="1 Hour",
    ),
]

# ---- App Service ----
PRICING_ITEMS += [
    _item(
        service_name="Azure App Service",
        service_family="Compute",
        product_name="Azure App Service Basic Plan",
        sku_name="B1",
        arm_sku_name="B1",
        meter_name="B1",
        retail_price=0.018,  # ~$13/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure App Service",
        service_family="Compute",
        product_name="Azure App Service Standard Plan",
        sku_name="S1",
        arm_sku_name="S1",
        meter_name="S1",
        retail_price=0.096,  # ~$70/month
        unit_of_measure="1 Hour",
    ),
    _item(
        service_name="Azure App Service",
        service_family="Compute",
        product_name="Azure App Service Premium v3 Plan",
        sku_name="P1v3",
        arm_sku_name="P1v3",
        meter_name="P1 v3",
        retail_price=0.189,  # ~$138/month
        unit_of_measure="1 Hour",
    ),
]

# ---- Storage ----
PRICING_ITEMS += [
    _item(
        service_name="Storage",
        service_family="Storage",
        product_name="Blob Storage",
        sku_name="Hot LRS",
        arm_sku_name="Standard_LRS",
        meter_name="Hot LRS Data Stored",
        retail_price=0.018,
        unit_of_measure="1 GB/Month",
    ),
    _item(
        service_name="Storage",
        service_family="Storage",
        product_name="Blob Storage",
        sku_name="Cool LRS",
        arm_sku_name="Standard_LRS",
        meter_name="Cool LRS Data Stored",
        retail_price=0.01,
        unit_of_measure="1 GB/Month",
    ),
    _item(
        service_name="Storage",
        service_family="Storage",
        product_name="Blob Storage",
        sku_name="Archive LRS",
        arm_sku_name="Standard_LRS",
        meter_name="Archive LRS Data Stored",
        retail_price=0.002,
        unit_of_measure="1 GB/Month",
    ),
]


# ---------------------------------------------------------------------------
# Minimal OData $filter parser
# ---------------------------------------------------------------------------


def _parse_filter(raw: Optional[str]) -> dict[str, str]:
    """Extract simple 'field eq value' clauses from an OData $filter string."""
    clauses: dict[str, str] = {}
    if not raw:
        return clauses
    parts = raw.split(" and ")
    for part in parts:
        part = part.strip()
        if " eq " in part:
            field, value = part.split(" eq ", 1)
            field = field.strip()
            value = value.strip().strip("'\"")
            clauses[field] = value
    return clauses


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "mock-azure-pricing"}


@app.get("/api/retail/prices")
async def retail_prices(
    filter: Optional[str] = Query(None, alias="$filter"),
    skip: int = Query(0, alias="$skip"),
    top: int = Query(100, alias="$top"),
):
    clauses = _parse_filter(filter)

    results = PRICING_ITEMS
    for field, value in clauses.items():
        results = [
            item
            for item in results
            if str(item.get(field, "")).lower() == value.lower()
        ]

    # Paginate
    page = results[skip : skip + top]
    next_link = None
    if skip + top < len(results):
        next_skip = skip + top
        qs = f"$skip={next_skip}&$top={top}"
        if filter:
            qs += f"&$filter={filter}"
        next_link = f"/api/retail/prices?{qs}"

    return {
        "BillingCurrency": "USD",
        "CustomerEntityId": "Default",
        "CustomerEntityType": "Retail",
        "Items": page,
        "NextPageLink": next_link,
        "Count": len(page),
    }
