"""Seed data -- roles, permissions, users, sample comparisons, knowledge, notifications

Revision ID: 005
Revises: 004
Create Date: 2025-01-01 00:00:00.000000

Seeds:
  - 4 system roles (Super Admin, Admin, Analyst, Viewer)
  - Permissions for all resources
  - Role-permission mappings
  - 4 seed users matching mock-oidc
  - Sample comparisons with items
  - Knowledge library entries
  - Notifications
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# ---------------------------------------------------------------------------
# Deterministic UUIDs
# ---------------------------------------------------------------------------

# Roles
ROLE_SUPER_ADMIN = "00000000-0000-4000-a000-000000000001"
ROLE_ADMIN = "00000000-0000-4000-a000-000000000002"
ROLE_ANALYST = "00000000-0000-4000-a000-000000000003"
ROLE_VIEWER = "00000000-0000-4000-a000-000000000004"

# Users
USER_ADMIN = "00000000-0000-4000-b000-000000000001"
USER_ANALYST_MGR = "00000000-0000-4000-b000-000000000002"
USER_ANALYST = "00000000-0000-4000-b000-000000000003"
USER_VIEWER = "00000000-0000-4000-b000-000000000004"

# Comparisons
COMP_1 = "00000000-0000-4000-c000-000000000001"
COMP_2 = "00000000-0000-4000-c000-000000000002"
COMP_3 = "00000000-0000-4000-c000-000000000003"
COMP_4 = "00000000-0000-4000-c000-000000000004"
COMP_5 = "00000000-0000-4000-c000-000000000005"
COMP_6 = "00000000-0000-4000-c000-000000000006"
COMP_7 = "00000000-0000-4000-c000-000000000007"
COMP_8 = "00000000-0000-4000-c000-000000000008"

# Comparison items
ITEM_BASE = "00000000-0000-4000-c100-00000000"  # + 4-digit suffix

# Knowledge entries
KE_1 = "00000000-0000-4000-d000-000000000001"
KE_2 = "00000000-0000-4000-d000-000000000002"
KE_3 = "00000000-0000-4000-d000-000000000003"
KE_4 = "00000000-0000-4000-d000-000000000004"
KE_5 = "00000000-0000-4000-d000-000000000005"
KE_6 = "00000000-0000-4000-d000-000000000006"
KE_7 = "00000000-0000-4000-d000-000000000007"
KE_8 = "00000000-0000-4000-d000-000000000008"

# Notifications
NOTIF_BASE = "00000000-0000-4000-e000-00000000000"  # + 1-digit suffix

# ---------------------------------------------------------------------------
# Permission definitions
# ---------------------------------------------------------------------------
PERMISSIONS = [
    # admin.users
    ("admin.users", "read", "View user list and details"),
    ("admin.users", "create", "Provision new users from directory"),
    ("admin.users", "update", "Edit user details and role assignment"),
    ("admin.users", "delete", "Remove users from the system"),
    # admin.roles
    ("admin.roles", "read", "View roles and their permissions"),
    ("admin.roles", "create", "Create custom roles"),
    ("admin.roles", "update", "Edit roles and assign permissions"),
    ("admin.roles", "delete", "Delete custom roles"),
    # admin.settings
    ("admin.settings", "read", "View application settings"),
    ("admin.settings", "update", "Modify application settings"),
    # admin.logs
    ("admin.logs", "read", "View activity logs"),
    ("admin.logs", "delete", "Purge activity logs"),
    # admin.prompts
    ("admin.prompts", "read", "View managed prompts"),
    ("admin.prompts", "create", "Create managed prompts"),
    ("admin.prompts", "update", "Edit managed prompts"),
    ("admin.prompts", "delete", "Delete managed prompts"),
    # comparisons
    ("comparisons", "read", "View cost comparisons"),
    ("comparisons", "create", "Create new cost comparisons"),
    ("comparisons", "update", "Edit and analyze comparisons"),
    ("comparisons", "delete", "Delete comparisons"),
    # knowledge
    ("knowledge", "read", "View knowledge library entries"),
    ("knowledge", "create", "Add knowledge library entries"),
    ("knowledge", "update", "Edit knowledge library entries"),
    ("knowledge", "delete", "Delete knowledge library entries"),
    # reports
    ("reports", "read", "View and download reports"),
    ("reports", "create", "Generate new reports"),
    ("reports", "delete", "Delete reports"),
    # chat
    ("chat", "read", "View chat sessions and history"),
    ("chat", "create", "Start chat sessions and send messages"),
    ("chat", "delete", "Delete chat sessions"),
    # dashboard
    ("dashboard", "read", "View dashboard statistics"),
]

# Role -> list of (resource, action) tuples
ROLE_PERMS = {
    ROLE_SUPER_ADMIN: [(r, a) for r, a, _ in PERMISSIONS],  # ALL
    ROLE_ADMIN: [(r, a) for r, a, _ in PERMISSIONS if not (r == "admin.logs" and a == "delete")],
    ROLE_ANALYST: [
        ("comparisons", "read"), ("comparisons", "create"), ("comparisons", "update"), ("comparisons", "delete"),
        ("knowledge", "read"), ("knowledge", "create"), ("knowledge", "update"), ("knowledge", "delete"),
        ("reports", "read"), ("reports", "create"),
        ("chat", "read"), ("chat", "create"), ("chat", "delete"),
        ("dashboard", "read"),
    ],
    ROLE_VIEWER: [
        ("comparisons", "read"),
        ("knowledge", "read"),
        ("reports", "read"),
        ("chat", "read"),
        ("dashboard", "read"),
    ],
}


def _perm_id(resource: str, action: str) -> str:
    """Generate a deterministic UUID for a permission based on resource.action."""
    import hashlib
    import uuid as _uuid
    key = f"{resource}.{action}"
    h = hashlib.md5(key.encode()).hexdigest()
    return str(_uuid.UUID(h))


def upgrade() -> None:
    conn = op.get_bind()

    # -----------------------------------------------------------------------
    # Roles (idempotent: skip if exists)
    # -----------------------------------------------------------------------
    roles = [
        (ROLE_SUPER_ADMIN, "Super Admin", "Full system access", True),
        (ROLE_ADMIN, "Admin", "Administrative access excluding log purge", True),
        (ROLE_ANALYST, "Analyst", "Cost analysis and knowledge management", True),
        (ROLE_VIEWER, "Viewer", "Read-only access to comparisons and reports", True),
    ]
    for rid, name, desc, is_system in roles:
        exists = conn.execute(
            sa.text("SELECT 1 FROM roles WHERE id = :id"),
            {"id": rid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO roles (id, name, description, is_system) "
                    "VALUES (:id, :name, :description, :is_system)"
                ),
                {"id": rid, "name": name, "description": desc, "is_system": is_system},
            )

    # -----------------------------------------------------------------------
    # Permissions (idempotent)
    # -----------------------------------------------------------------------
    for resource, action, description in PERMISSIONS:
        pid = _perm_id(resource, action)
        exists = conn.execute(
            sa.text("SELECT 1 FROM permissions WHERE id = :id"),
            {"id": pid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO permissions (id, resource, action, description) "
                    "VALUES (:id, :resource, :action, :description)"
                ),
                {"id": pid, "resource": resource, "action": action, "description": description},
            )

    # -----------------------------------------------------------------------
    # Role-Permission mappings (idempotent)
    # -----------------------------------------------------------------------
    for role_id, perms in ROLE_PERMS.items():
        for resource, action in perms:
            pid = _perm_id(resource, action)
            exists = conn.execute(
                sa.text(
                    "SELECT 1 FROM role_permissions WHERE role_id = :rid AND permission_id = :pid"
                ),
                {"rid": role_id, "pid": pid},
            ).fetchone()
            if not exists:
                conn.execute(
                    sa.text(
                        "INSERT INTO role_permissions (role_id, permission_id) "
                        "VALUES (:rid, :pid)"
                    ),
                    {"rid": role_id, "pid": pid},
                )

    # -----------------------------------------------------------------------
    # Users (idempotent)
    # -----------------------------------------------------------------------
    users = [
        (USER_ADMIN, "mock-admin", "admin@cloud-cost-analyzer.local", "Admin User", ROLE_SUPER_ADMIN),
        (USER_ANALYST_MGR, "mock-analyst", "analyst@cloud-cost-analyzer.local", "Analyst Manager", ROLE_ADMIN),
        (USER_ANALYST, "mock-user", "user@cloud-cost-analyzer.local", "Cost Analyst", ROLE_ANALYST),
        (USER_VIEWER, "mock-viewer", "viewer@cloud-cost-analyzer.local", "Report Viewer", ROLE_VIEWER),
    ]
    for uid, sub, email, name, role_id in users:
        exists = conn.execute(
            sa.text("SELECT 1 FROM users WHERE id = :id"),
            {"id": uid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO users (id, oidc_subject, email, display_name, role_id) "
                    "VALUES (:id, :sub, :email, :name, :role_id)"
                ),
                {"id": uid, "sub": sub, "email": email, "name": name, "role_id": role_id},
            )

    # -----------------------------------------------------------------------
    # Sample Comparisons
    # -----------------------------------------------------------------------
    comparisons = [
        (COMP_1, "PostgreSQL vs Cosmos DB", "Compare managed PostgreSQL with Cosmos DB for transactional workloads", "published", USER_ANALYST, "15600.00", "32.50",
         "Azure Database for PostgreSQL offers significant savings for traditional RDBMS workloads. Consider Cosmos DB only when you need multi-region writes or guaranteed single-digit millisecond latency."),
        (COMP_2, "Container Apps vs AKS", "Compare serverless containers with managed Kubernetes", "published", USER_ANALYST, "8400.00", "28.00",
         "Azure Container Apps provides a simpler operational model with lower costs for most microservice workloads. AKS is better suited for complex orchestration needs."),
        (COMP_3, "Blob Storage vs Data Lake Gen2", "Compare storage options for analytics workloads", "published", USER_ANALYST_MGR, "4200.00", "15.00",
         "Data Lake Storage Gen2 offers hierarchical namespace and better integration with analytics tools at a modest premium over standard Blob Storage."),
        (COMP_4, "App Service vs Container Apps", "Compare PaaS web hosting options", "draft", USER_ANALYST, None, None, None),
        (COMP_5, "SQL Database vs SQL Managed Instance", "Compare Azure SQL deployment options for enterprise migration", "published", USER_ADMIN, "22800.00", "38.00",
         "SQL Managed Instance provides near-complete SQL Server compatibility, making it ideal for lift-and-shift migrations despite higher costs."),
        (COMP_6, "Functions vs Logic Apps", "Compare serverless compute for event-driven architectures", "published", USER_ANALYST, "3600.00", "45.00",
         "Azure Functions is more cost-effective for high-volume, simple event processing. Logic Apps excels at complex orchestration with built-in connectors."),
        (COMP_7, "Front Door vs Application Gateway", "Compare load balancing and CDN options", "draft", USER_ANALYST_MGR, None, None, None),
        (COMP_8, "Redis Cache vs Cosmos DB (Table API)", "Compare caching and key-value store solutions", "published", USER_ANALYST, "7200.00", "40.00",
         "Azure Cache for Redis delivers superior performance for session caching and real-time data. Cosmos DB Table API is better for globally distributed key-value needs."),
    ]
    for cid, title, desc, cstatus, created_by, savings, roi, rec in comparisons:
        exists = conn.execute(
            sa.text("SELECT 1 FROM comparisons WHERE id = :id"),
            {"id": cid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO comparisons (id, title, description, status, created_by_id, annual_savings, roi_percentage, recommendation) "
                    "VALUES (:id, :title, :description, :status, :created_by_id, :annual_savings, :roi_percentage, :recommendation)"
                ),
                {
                    "id": cid, "title": title, "description": desc, "status": cstatus,
                    "created_by_id": created_by, "annual_savings": savings,
                    "roi_percentage": roi, "recommendation": rec,
                },
            )

    # -----------------------------------------------------------------------
    # Comparison Items
    # -----------------------------------------------------------------------
    items = [
        # Comp 1: PostgreSQL vs Cosmos DB
        (f"{ITEM_BASE}0001", COMP_1, "Azure Database for PostgreSQL", "database", "GP_Gen5_4", "eastus", "350.00", "4200.00", '{"vCores": 4, "storage_gb": 256, "tier": "General Purpose"}', "azure_retail"),
        (f"{ITEM_BASE}0002", COMP_1, "Azure Cosmos DB", "database", "Standard", "eastus", "650.00", "7800.00", '{"RUs": 10000, "storage_gb": 256, "consistency": "Session"}', "azure_retail"),
        # Comp 2: Container Apps vs AKS
        (f"{ITEM_BASE}0003", COMP_2, "Azure Container Apps", "compute", "Consumption", "eastus", "180.00", "2160.00", '{"vCPU": 2, "memory_gb": 4, "replicas": 3}', "azure_retail"),
        (f"{ITEM_BASE}0004", COMP_2, "Azure Kubernetes Service", "compute", "Standard_D4s_v3", "eastus", "880.00", "10560.00", '{"nodes": 3, "vCPU_per_node": 4, "memory_gb_per_node": 16}', "azure_retail"),
        # Comp 3: Blob vs Data Lake
        (f"{ITEM_BASE}0005", COMP_3, "Azure Blob Storage", "storage", "Hot_LRS", "eastus", "200.00", "2400.00", '{"capacity_tb": 10, "tier": "Hot", "redundancy": "LRS"}', "azure_retail"),
        (f"{ITEM_BASE}0006", COMP_3, "Azure Data Lake Gen2", "storage", "Hot_LRS_HNS", "eastus", "230.00", "2760.00", '{"capacity_tb": 10, "tier": "Hot", "redundancy": "LRS", "hns": true}', "azure_retail"),
        # Comp 4: App Service vs Container Apps
        (f"{ITEM_BASE}0007", COMP_4, "Azure App Service", "compute", "P1v3", "eastus", "145.00", "1740.00", '{"vCPU": 2, "memory_gb": 8, "tier": "Premium V3"}', "azure_retail"),
        (f"{ITEM_BASE}0008", COMP_4, "Azure Container Apps", "compute", "Consumption", "eastus", "95.00", "1140.00", '{"vCPU": 1, "memory_gb": 2, "replicas": 2}', "azure_retail"),
        # Comp 5: SQL DB vs SQL MI
        (f"{ITEM_BASE}0009", COMP_5, "Azure SQL Database", "database", "GP_Gen5_8", "eastus", "900.00", "10800.00", '{"vCores": 8, "storage_gb": 512, "tier": "General Purpose"}', "azure_retail"),
        (f"{ITEM_BASE}0010", COMP_5, "Azure SQL Managed Instance", "database", "GP_Gen5_8", "eastus", "2800.00", "33600.00", '{"vCores": 8, "storage_gb": 512, "tier": "General Purpose", "full_sql_compat": true}', "azure_retail"),
        # Comp 6: Functions vs Logic Apps
        (f"{ITEM_BASE}0011", COMP_6, "Azure Functions", "compute", "Consumption", "eastus", "120.00", "1440.00", '{"executions_monthly": 5000000, "memory_gb": 1.5}', "azure_retail"),
        (f"{ITEM_BASE}0012", COMP_6, "Azure Logic Apps", "compute", "Consumption", "eastus", "450.00", "5400.00", '{"actions_monthly": 500000, "connectors": 15}', "azure_retail"),
        # Comp 7: Front Door vs App Gateway
        (f"{ITEM_BASE}0013", COMP_7, "Azure Front Door", "networking", "Standard", "global", "450.00", "5400.00", '{"routing_rules": 5, "custom_domains": 3, "waf": true}', "azure_retail"),
        (f"{ITEM_BASE}0014", COMP_7, "Azure Application Gateway", "networking", "WAF_v2", "eastus", "380.00", "4560.00", '{"capacity_units": 2, "waf": true, "ssl_offload": true}', "azure_retail"),
        # Comp 8: Redis vs Cosmos Table
        (f"{ITEM_BASE}0015", COMP_8, "Azure Cache for Redis", "database", "C3_Standard", "eastus", "250.00", "3000.00", '{"cache_gb": 13, "tier": "Standard", "replicas": 1}', "azure_retail"),
        (f"{ITEM_BASE}0016", COMP_8, "Azure Cosmos DB (Table API)", "database", "Standard", "eastus", "850.00", "10200.00", '{"RUs": 8000, "storage_gb": 50, "api": "Table"}', "azure_retail"),
    ]
    for iid, comp_id, sname, stype, sku, region, mcost, acost, specs, psource in items:
        exists = conn.execute(
            sa.text("SELECT 1 FROM comparison_items WHERE id = :id"),
            {"id": iid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO comparison_items (id, comparison_id, service_name, service_type, sku, region, monthly_cost, annual_cost, specs, pricing_source) "
                    "VALUES (:id, :cid, :sname, :stype, :sku, :region, :mcost, :acost, CAST(:specs AS jsonb), :psource)"
                ),
                {
                    "id": iid, "cid": comp_id, "sname": sname, "stype": stype,
                    "sku": sku, "region": region, "mcost": mcost, "acost": acost,
                    "specs": specs, "psource": psource,
                },
            )

    # -----------------------------------------------------------------------
    # Knowledge Library Entries
    # -----------------------------------------------------------------------
    knowledge_entries = [
        (KE_1, "Reserved Instances vs Pay-As-You-Go", "database",
         "When should I use Reserved Instances instead of pay-as-you-go pricing for Azure SQL Database?",
         "Reserved Instances (RIs) provide up to 72% cost savings compared to pay-as-you-go pricing for Azure SQL Database. "
         "RIs are ideal for predictable workloads with steady-state resource consumption. A 1-year RI offers ~33% savings, "
         "while a 3-year RI offers up to 72%. For development/test environments or workloads with variable demand, "
         "pay-as-you-go or elastic pools may be more cost-effective.",
         '["Azure SQL Database"]', "45000.00", USER_ANALYST, True),
        (KE_2, "Cosmos DB Partition Key Strategy", "database",
         "How does Cosmos DB partition key selection affect costs?",
         "Choosing the right partition key in Cosmos DB directly impacts costs through RU consumption efficiency. "
         "A well-chosen partition key distributes data and requests evenly, minimizing hot partitions that require "
         "over-provisioning RUs. Poor partition keys can lead to 3-10x higher RU costs due to cross-partition queries "
         "and uneven distribution. Use the partition key advisor in Azure Portal for guidance.",
         '["Azure Cosmos DB"]', "28000.00", USER_ANALYST, True),
        (KE_3, "AKS Node Pool Sizing", "compute",
         "What is the most cost-effective node pool configuration for AKS?",
         "For cost optimization in AKS, consider: (1) Use spot node pools for fault-tolerant workloads (up to 90% savings), "
         "(2) Right-size nodes using the VPA (Vertical Pod Autoscaler), (3) Use the cluster autoscaler to scale node counts "
         "dynamically, (4) Choose B-series VMs for dev/test, D-series for general workloads, and F-series for CPU-intensive tasks. "
         "Enable AKS cost analysis add-on for detailed per-namespace cost visibility.",
         '["Azure Kubernetes Service"]', "36000.00", USER_ANALYST_MGR, True),
        (KE_4, "Storage Tiering Strategy", "storage",
         "How should I configure Azure Storage lifecycle management to optimize costs?",
         "Implement automated lifecycle management policies: move data to Cool tier after 30 days of inactivity "
         "(50% cheaper than Hot), Archive after 90 days (90% cheaper than Hot). Use access tracking to identify "
         "truly cold data. For Data Lake Gen2, the same tiers apply with HNS enabled. Consider that retrieval costs "
         "from Archive are higher, so model your access patterns before setting policies.",
         '["Azure Blob Storage", "Azure Data Lake Gen2"]', "18000.00", USER_ANALYST, False),
        (KE_5, "Azure Functions vs Container Apps for Microservices", "compute",
         "When should I choose Azure Functions over Container Apps for microservices?",
         "Azure Functions excels for event-driven, short-lived workloads (< 10 min execution). The consumption plan "
         "charges only for execution time, making it extremely cost-effective for sporadic workloads. Container Apps "
         "is better for long-running services, gRPC workloads, or when you need more control over the runtime. "
         "Container Apps also supports scale-to-zero and is more predictable for sustained throughput.",
         '["Azure Functions", "Azure Container Apps"]', "12000.00", USER_ANALYST, True),
        (KE_6, "Network Egress Cost Optimization", "networking",
         "How can I minimize Azure network egress costs?",
         "Network egress is one of the most overlooked Azure cost drivers. Strategies: (1) Use Azure CDN or Front Door "
         "to cache content closer to users, (2) Keep data transfers within the same region when possible (intra-region "
         "is free), (3) Use Private Endpoints instead of public endpoints to avoid egress charges for PaaS services, "
         "(4) Compress data before transfer, (5) Consider Azure ExpressRoute for predictable high-volume egress.",
         '["Azure Front Door", "Azure CDN", "Azure ExpressRoute"]', "24000.00", USER_ADMIN, True),
        (KE_7, "Dev/Test Pricing Benefits", "compute",
         "What Azure dev/test pricing discounts are available?",
         "Azure Dev/Test pricing offers significant savings: (1) No license costs for Windows VMs (up to 40% savings), "
         "(2) Reduced rates on Azure SQL Database, App Service, and other PaaS services, (3) Available through Visual Studio "
         "subscriptions and Enterprise Dev/Test offers. Key requirement: workloads must be non-production. "
         "Combine with B-series VMs and auto-shutdown schedules for maximum dev/test savings.",
         '["Azure Virtual Machines", "Azure SQL Database", "Azure App Service"]', "32000.00", USER_ANALYST_MGR, False),
        (KE_8, "Azure Hybrid Benefit Impact", "compute",
         "How much can Azure Hybrid Benefit save on VM and SQL costs?",
         "Azure Hybrid Benefit (AHB) allows reuse of on-premises Windows Server and SQL Server licenses on Azure: "
         "(1) Windows Server VMs: save up to 40%, or up to 80% combined with Reserved Instances, "
         "(2) SQL Server: save up to 55% on Azure SQL Database/MI, or up to 80% with RIs, "
         "(3) Requires Software Assurance or qualifying subscription licenses. "
         "Track eligible licenses using Azure Hybrid Benefit management tools in the portal.",
         '["Azure Virtual Machines", "Azure SQL Database", "Azure SQL Managed Instance"]', "55000.00", USER_ANALYST, True),
    ]
    for kid, title, category, question, answer, services, impact, created_by, verified in knowledge_entries:
        exists = conn.execute(
            sa.text("SELECT 1 FROM knowledge_entries WHERE id = :id"),
            {"id": kid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO knowledge_entries (id, title, question, answer, category, services_compared, annual_impact, created_by_id, is_verified) "
                    "VALUES (:id, :title, :question, :answer, :category, CAST(:services AS jsonb), :impact, :created_by, :verified)"
                ),
                {
                    "id": kid, "title": title, "question": question, "answer": answer,
                    "category": category, "services": services, "impact": impact,
                    "created_by": created_by, "verified": verified,
                },
            )

    # -----------------------------------------------------------------------
    # Notifications
    # -----------------------------------------------------------------------
    notifications = [
        (f"{NOTIF_BASE}1", None, "SYSTEM_ALERT", "Welcome to Cloud Cost Analyzer",
         "Your Azure cost analysis platform is ready. Start by creating a comparison or exploring the knowledge library.",
         None, None, "system"),
        (f"{NOTIF_BASE}2", USER_ANALYST, "COMPARISON_COMPLETE", "PostgreSQL vs Cosmos DB analysis complete",
         "The AI analysis for your PostgreSQL vs Cosmos DB comparison is ready. Annual savings of $15,600 identified.",
         "Comparison", COMP_1, "cost-analyzer-agent"),
        (f"{NOTIF_BASE}3", USER_ANALYST, "COMPARISON_COMPLETE", "Container Apps vs AKS analysis complete",
         "The AI analysis for your Container Apps vs AKS comparison is ready. Annual savings of $8,400 identified.",
         "Comparison", COMP_2, "cost-analyzer-agent"),
        (f"{NOTIF_BASE}4", USER_ANALYST_MGR, "KNOWLEDGE_ADDED", "New knowledge entry: AKS Node Pool Sizing",
         "A new verified knowledge entry about AKS node pool cost optimization has been added to the library.",
         "KnowledgeEntry", KE_3, "system"),
        (f"{NOTIF_BASE}5", None, "SYSTEM_ALERT", "Azure Pricing API Updated",
         "Azure retail pricing data has been refreshed. Some comparison results may have changed. Review active comparisons.",
         None, None, "pricing-sync-agent"),
        (f"{NOTIF_BASE}6", USER_ADMIN, "REPORT_READY", "Monthly Cost Optimization Report",
         "The monthly cost optimization summary report is ready for review and download.",
         "Report", None, "report-generator-agent"),
        (f"{NOTIF_BASE}7", USER_ANALYST, "KNOWLEDGE_ADDED", "New knowledge entry: Azure Hybrid Benefit",
         "A new knowledge entry about Azure Hybrid Benefit cost savings has been added to the library.",
         "KnowledgeEntry", KE_8, "system"),
    ]
    for nid, recipient, ntype, title, message, entity_type, entity_id, sent_by in notifications:
        exists = conn.execute(
            sa.text("SELECT 1 FROM notifications WHERE id = :id"),
            {"id": nid},
        ).fetchone()
        if not exists:
            conn.execute(
                sa.text(
                    "INSERT INTO notifications (id, recipient_id, notification_type, title, message, "
                    "related_entity_type, related_entity_id, sent_by, sent_at, status) "
                    "VALUES (:id, :recipient_id, :ntype, :title, :message, "
                    ":entity_type, :entity_id, :sent_by, now(), 'SENT')"
                ),
                {
                    "id": nid, "recipient_id": recipient, "ntype": ntype,
                    "title": title, "message": message, "entity_type": entity_type,
                    "entity_id": entity_id, "sent_by": sent_by,
                },
            )


def downgrade() -> None:
    conn = op.get_bind()

    # Delete in reverse dependency order
    conn.execute(sa.text("DELETE FROM notifications"))
    conn.execute(sa.text("DELETE FROM knowledge_entries"))
    conn.execute(sa.text("DELETE FROM comparison_items"))
    conn.execute(sa.text("DELETE FROM comparisons"))
    conn.execute(sa.text("DELETE FROM users"))
    conn.execute(sa.text("DELETE FROM role_permissions"))
    conn.execute(sa.text("DELETE FROM permissions"))
    conn.execute(sa.text("DELETE FROM roles"))
