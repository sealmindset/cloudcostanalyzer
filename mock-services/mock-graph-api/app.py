"""Mock Microsoft Graph API for local development."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Mock Graph API", version="1.0.0")

# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SUBSCRIPTIONS = [
    {
        "id": "/subscriptions/00000000-1111-2222-3333-444444444444",
        "subscriptionId": "00000000-1111-2222-3333-444444444444",
        "displayName": "CCA-Production",
        "state": "Enabled",
        "tenantId": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
    {
        "id": "/subscriptions/11111111-2222-3333-4444-555555555555",
        "subscriptionId": "11111111-2222-3333-4444-555555555555",
        "displayName": "CCA-Staging",
        "state": "Enabled",
        "tenantId": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
    {
        "id": "/subscriptions/22222222-3333-4444-5555-666666666666",
        "subscriptionId": "22222222-3333-4444-5555-666666666666",
        "displayName": "CCA-Development",
        "state": "Enabled",
        "tenantId": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
]

# Resources keyed by subscription ID
RESOURCES: dict[str, list[dict]] = {
    # ---------- Production ----------
    "00000000-1111-2222-3333-444444444444": [
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.DBforPostgreSQL/flexibleServers/cca-prod-pg",
            "name": "cca-prod-pg",
            "type": "Microsoft.DBforPostgreSQL/flexibleServers",
            "location": "eastus2",
            "properties": {
                "administratorLogin": "ccaadmin",
                "version": "16",
                "state": "Ready",
                "fullyQualifiedDomainName": "cca-prod-pg.postgres.database.azure.com",
                "storage": {"storageSizeGB": 128},
                "sku": {"name": "Standard_D4s_v3", "tier": "GeneralPurpose", "capacity": 4},
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.DocumentDB/databaseAccounts/cca-prod-cosmos",
            "name": "cca-prod-cosmos",
            "type": "Microsoft.DocumentDB/databaseAccounts",
            "location": "eastus2",
            "properties": {
                "databaseAccountOfferType": "Standard",
                "consistencyPolicy": {"defaultConsistencyLevel": "Session"},
                "enableMultipleWriteLocations": False,
                "provisionedThroughput": 1000,
                "totalStorageGB": 50,
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.App/containerApps/cca-prod-api",
            "name": "cca-prod-api",
            "type": "Microsoft.App/containerApps",
            "location": "eastus2",
            "properties": {
                "provisioningState": "Succeeded",
                "managedEnvironmentId": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.App/managedEnvironments/cca-prod-env",
                "template": {
                    "containers": [
                        {
                            "name": "api",
                            "image": "cca.azurecr.io/api:latest",
                            "resources": {"cpu": 1.0, "memory": "2Gi"},
                        }
                    ],
                    "scale": {"minReplicas": 2, "maxReplicas": 10},
                },
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.ContainerService/managedClusters/cca-prod-aks",
            "name": "cca-prod-aks",
            "type": "Microsoft.ContainerService/managedClusters",
            "location": "eastus2",
            "properties": {
                "kubernetesVersion": "1.29.2",
                "dnsPrefix": "cca-prod-aks",
                "agentPoolProfiles": [
                    {
                        "name": "systempool",
                        "count": 3,
                        "vmSize": "Standard_D4s_v3",
                        "osType": "Linux",
                        "mode": "System",
                    },
                    {
                        "name": "userpool",
                        "count": 5,
                        "vmSize": "Standard_D4s_v3",
                        "osType": "Linux",
                        "mode": "User",
                    },
                ],
                "sku": {"name": "Standard", "tier": "Standard"},
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.Web/sites/cca-prod-webapp",
            "name": "cca-prod-webapp",
            "type": "Microsoft.Web/sites",
            "location": "eastus2",
            "properties": {
                "state": "Running",
                "serverFarmId": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.Web/serverfarms/cca-prod-plan",
                "sku": {"name": "P1v3", "tier": "PremiumV3"},
                "kind": "app,linux",
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.Storage/storageAccounts/ccaprodstorage",
            "name": "ccaprodstorage",
            "type": "Microsoft.Storage/storageAccounts",
            "location": "eastus2",
            "properties": {
                "accessTier": "Hot",
                "kind": "StorageV2",
                "sku": {"name": "Standard_LRS"},
                "primaryEndpoints": {
                    "blob": "https://ccaprodstorage.blob.core.windows.net/",
                },
                "usedCapacityGB": 500,
            },
        },
        {
            "id": "/subscriptions/00000000-1111-2222-3333-444444444444/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/cca-prod-vm-01",
            "name": "cca-prod-vm-01",
            "type": "Microsoft.Compute/virtualMachines",
            "location": "eastus2",
            "properties": {
                "vmId": "vm-prod-001",
                "hardwareProfile": {"vmSize": "Standard_D4s_v5"},
                "osProfile": {"computerName": "cca-prod-vm-01", "adminUsername": "ccaadmin"},
                "storageProfile": {
                    "osDisk": {"diskSizeGB": 128, "managedDisk": {"storageAccountType": "Premium_LRS"}},
                },
                "powerState": "running",
            },
        },
    ],
    # ---------- Staging ----------
    "11111111-2222-3333-4444-555555555555": [
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.DBforPostgreSQL/flexibleServers/cca-stg-pg",
            "name": "cca-stg-pg",
            "type": "Microsoft.DBforPostgreSQL/flexibleServers",
            "location": "eastus2",
            "properties": {
                "administratorLogin": "ccaadmin",
                "version": "16",
                "state": "Ready",
                "fullyQualifiedDomainName": "cca-stg-pg.postgres.database.azure.com",
                "storage": {"storageSizeGB": 64},
                "sku": {"name": "Standard_D2s_v3", "tier": "GeneralPurpose", "capacity": 2},
            },
        },
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.DocumentDB/databaseAccounts/cca-stg-cosmos",
            "name": "cca-stg-cosmos",
            "type": "Microsoft.DocumentDB/databaseAccounts",
            "location": "eastus2",
            "properties": {
                "databaseAccountOfferType": "Standard",
                "consistencyPolicy": {"defaultConsistencyLevel": "Session"},
                "enableMultipleWriteLocations": False,
                "provisionedThroughput": 400,
                "totalStorageGB": 10,
            },
        },
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.App/containerApps/cca-stg-api",
            "name": "cca-stg-api",
            "type": "Microsoft.App/containerApps",
            "location": "eastus2",
            "properties": {
                "provisioningState": "Succeeded",
                "managedEnvironmentId": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.App/managedEnvironments/cca-stg-env",
                "template": {
                    "containers": [
                        {
                            "name": "api",
                            "image": "cca.azurecr.io/api:staging",
                            "resources": {"cpu": 0.5, "memory": "1Gi"},
                        }
                    ],
                    "scale": {"minReplicas": 1, "maxReplicas": 3},
                },
            },
        },
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.Web/sites/cca-stg-webapp",
            "name": "cca-stg-webapp",
            "type": "Microsoft.Web/sites",
            "location": "eastus2",
            "properties": {
                "state": "Running",
                "serverFarmId": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.Web/serverfarms/cca-stg-plan",
                "sku": {"name": "S1", "tier": "Standard"},
                "kind": "app,linux",
            },
        },
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.Compute/virtualMachines/cca-stg-vm-01",
            "name": "cca-stg-vm-01",
            "type": "Microsoft.Compute/virtualMachines",
            "location": "eastus2",
            "properties": {
                "vmId": "vm-stg-001",
                "hardwareProfile": {"vmSize": "Standard_D2s_v5"},
                "osProfile": {"computerName": "cca-stg-vm-01", "adminUsername": "ccaadmin"},
                "storageProfile": {
                    "osDisk": {"diskSizeGB": 64, "managedDisk": {"storageAccountType": "Standard_LRS"}},
                },
                "powerState": "running",
            },
        },
        {
            "id": "/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/rg-staging/providers/Microsoft.Storage/storageAccounts/ccastgstorage",
            "name": "ccastgstorage",
            "type": "Microsoft.Storage/storageAccounts",
            "location": "eastus2",
            "properties": {
                "accessTier": "Cool",
                "kind": "StorageV2",
                "sku": {"name": "Standard_LRS"},
                "primaryEndpoints": {
                    "blob": "https://ccastgstorage.blob.core.windows.net/",
                },
                "usedCapacityGB": 50,
            },
        },
    ],
    # ---------- Development ----------
    "22222222-3333-4444-5555-666666666666": [
        {
            "id": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.DBforPostgreSQL/flexibleServers/cca-dev-pg",
            "name": "cca-dev-pg",
            "type": "Microsoft.DBforPostgreSQL/flexibleServers",
            "location": "eastus2",
            "properties": {
                "administratorLogin": "ccaadmin",
                "version": "16",
                "state": "Ready",
                "fullyQualifiedDomainName": "cca-dev-pg.postgres.database.azure.com",
                "storage": {"storageSizeGB": 32},
                "sku": {"name": "Standard_B2s", "tier": "Burstable", "capacity": 2},
            },
        },
        {
            "id": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.App/containerApps/cca-dev-api",
            "name": "cca-dev-api",
            "type": "Microsoft.App/containerApps",
            "location": "eastus2",
            "properties": {
                "provisioningState": "Succeeded",
                "managedEnvironmentId": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.App/managedEnvironments/cca-dev-env",
                "template": {
                    "containers": [
                        {
                            "name": "api",
                            "image": "cca.azurecr.io/api:dev",
                            "resources": {"cpu": 0.25, "memory": "0.5Gi"},
                        }
                    ],
                    "scale": {"minReplicas": 0, "maxReplicas": 2},
                },
            },
        },
        {
            "id": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.Web/sites/cca-dev-webapp",
            "name": "cca-dev-webapp",
            "type": "Microsoft.Web/sites",
            "location": "eastus2",
            "properties": {
                "state": "Running",
                "serverFarmId": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.Web/serverfarms/cca-dev-plan",
                "sku": {"name": "B1", "tier": "Basic"},
                "kind": "app,linux",
            },
        },
        {
            "id": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.Compute/virtualMachines/cca-dev-vm-01",
            "name": "cca-dev-vm-01",
            "type": "Microsoft.Compute/virtualMachines",
            "location": "eastus2",
            "properties": {
                "vmId": "vm-dev-001",
                "hardwareProfile": {"vmSize": "Standard_B2s"},
                "osProfile": {"computerName": "cca-dev-vm-01", "adminUsername": "ccaadmin"},
                "storageProfile": {
                    "osDisk": {"diskSizeGB": 32, "managedDisk": {"storageAccountType": "Standard_LRS"}},
                },
                "powerState": "running",
            },
        },
        {
            "id": "/subscriptions/22222222-3333-4444-5555-666666666666/resourceGroups/rg-dev/providers/Microsoft.Storage/storageAccounts/ccadevstorage",
            "name": "ccadevstorage",
            "type": "Microsoft.Storage/storageAccounts",
            "location": "eastus2",
            "properties": {
                "accessTier": "Hot",
                "kind": "StorageV2",
                "sku": {"name": "Standard_LRS"},
                "primaryEndpoints": {
                    "blob": "https://ccadevstorage.blob.core.windows.net/",
                },
                "usedCapacityGB": 10,
            },
        },
    ],
}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "mock-graph-api"}


@app.get("/v1.0/subscriptions")
async def list_subscriptions():
    return {"value": SUBSCRIPTIONS}


@app.get("/v1.0/subscriptions/{sub_id}/resources")
async def list_resources(sub_id: str):
    resources = RESOURCES.get(sub_id, [])
    return {"value": resources}
