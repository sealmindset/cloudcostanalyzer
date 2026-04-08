# CloudCostAnalyzer

AI-powered Azure cost analysis and ROI tool that replaces gut-feel opinions with data-backed decisions. Pull real Azure pricing data, compare services side-by-side, calculate ROI for migrations, and share findings across your organization.

## Features

- **Cost Comparisons** -- Compare Azure services (e.g., PostgreSQL vs Cosmos DB, Container Apps vs managed services) with real pricing data
- **AI Chat** -- Natural language interface for cost analysis scenarios and what-if questions
- **Knowledge Library** -- Shared catalog of past analyses so the AI can direct users to existing answers
- **PDF Reports** -- Export comparisons and analyses as PDF reports for stakeholder review
- **Dashboard** -- Overview of savings opportunities, active comparisons, and organization-wide metrics
- **Admin Panel** -- Manage AI prompts, user roles, application settings, and activity logs

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, TanStack Table |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2.0, Pydantic |
| Database | PostgreSQL 16 |
| Auth | OIDC (Azure AD / Entra ID), stateless JWT |
| AI | Azure AI Foundry (Claude models) |
| Containerization | Docker Compose |

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop) or [Rancher Desktop](https://rancherdesktop.io)
- Git

## Quick Start

```bash
# Clone the repository
git clone <repo-url> && cd cloud-cost-analyzer

# Start the app (frontend + backend + database)
docker compose up --build

# In a separate terminal, start mock services for local development
docker compose --profile dev up --build

# Seed mock services with test users
bash scripts/seed-mock-services.sh
```

The app will be available at:
- **Frontend:** http://localhost:3100
- **Backend API:** http://localhost:8000/docs
- **Mock OIDC:** http://localhost:10090

## Test Users

| Role | Name | Email |
|------|------|-------|
| Super Admin | Admin User | admin@cloudcostanalyzer.local |
| Admin | Analyst Manager | manager@cloudcostanalyzer.local |
| Analyst | Cost Analyst | analyst@cloudcostanalyzer.local |
| Viewer | Report Viewer | viewer@cloudcostanalyzer.local |

## Project Structure

```
cloud-cost-analyzer/
  backend/                  # FastAPI backend
    app/
      models/               # SQLAlchemy models
      routers/              # API route handlers
      schemas/              # Pydantic request/response schemas
      services/             # Azure API clients
      middleware/            # Auth, logging, permissions
    alembic/                # Database migrations
  frontend/                 # Next.js frontend
    app/(auth)/             # Authenticated pages
    components/             # Reusable UI components
    lib/                    # Utilities, API client, auth
  mock-services/            # Local development mocks
    mock-oidc/              # OIDC identity provider
    mock-graph-api/         # Microsoft Graph API mock
    mock-azure-pricing/     # Azure Retail Prices API mock
  scripts/                  # Setup and seed scripts
  e2e/                      # Playwright end-to-end tests
```

## Roles & Permissions

- **Super Admin** -- Full access to all features including user management, role configuration, AI prompt editing, and settings
- **Admin** -- Manage comparisons, knowledge, reports, and view activity logs
- **Analyst** -- Create and manage comparisons, chat with AI, contribute to knowledge library, generate reports
- **Viewer** -- View comparisons, knowledge library, reports, and dashboard (read-only)

## Environment Variables

Copy `.env.example` to `.env` for local development. Key variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Secret for signing JWT tokens (min 32 chars) |
| `OIDC_ISSUER_URL` | OIDC provider URL |
| `AZURE_GRAPH_API_URL` | Microsoft Graph API endpoint |
| `AZURE_PRICING_API_URL` | Azure Retail Prices API endpoint |
| `AI_PROVIDER` | AI provider (anthropic_foundry) |
| `ENFORCE_SECRETS` | Set to `true` in production |

## Deployment

For production deployment to Azure, use the `/ship-it` workflow which handles:
- Azure Container Apps provisioning
- PostgreSQL Flexible Server setup
- Entra ID app registration
- CI/CD pipeline configuration
