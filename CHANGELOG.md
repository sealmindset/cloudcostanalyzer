# Changelog

## [0.1.0] - 2026-04-07

### Added
- Initial project scaffold with FastAPI backend and Next.js frontend
- OIDC authentication flow with Azure AD (Entra ID) support
- Database-driven RBAC with 4 roles: Super Admin, Admin, Analyst, Viewer
- Cost comparison engine with side-by-side Azure service analysis
- AI chat interface for natural language cost analysis queries
- Knowledge library for cataloging and sharing past analyses
- PDF report generation for stakeholder review
- Dashboard with savings metrics and recent activity
- Notification system with bell dropdown and polling
- Admin panel: user management, role configuration, AI prompt editor, settings, activity logs
- Mock services for local development (OIDC, Graph API, Azure Pricing)
- Docker Compose setup with dev profile for mock services
- Database migrations with seed data (roles, permissions, users, sample comparisons)
- Command palette (Cmd+K) quick search across all pages
- Light/dark/system theme toggle
