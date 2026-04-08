from pydantic_settings import BaseSettings


_WEAK_SECRETS = {"change-me-in-production", "secret", "changeme", ""}


class Settings(BaseSettings):
    # OIDC
    OIDC_ISSUER_URL: str = "http://mock-oidc:10090"
    OIDC_EXTERNAL_URL: str = "http://localhost:10090"
    OIDC_CLIENT_ID: str = "mock-oidc-client"
    OIDC_CLIENT_SECRET: str = "mock-oidc-secret"
    # JWT
    JWT_SECRET: str = "change-me-in-production"
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://cloud-cost-analyzer:cloud-cost-analyzer@db:5432/cloud-cost-analyzer"
    # URLs
    FRONTEND_URL: str = "http://localhost:3100"
    BACKEND_URL: str = "http://localhost:8000"
    # Security
    ENFORCE_SECRETS: bool = False
    # Activity Log
    LOG_BUFFER_SIZE: int = 10000
    # Azure service URLs
    AZURE_GRAPH_API_URL: str = "http://mock-graph-api:9001"
    AZURE_PRICING_API_URL: str = "http://mock-azure-pricing:9002"
    # AI provider configuration
    AI_PROVIDER: str = "anthropic_foundry"
    AI_MODEL_HEAVY: str = "cogdep-aifoundry-dev-eus2-claude-opus-4-6"
    AI_MODEL_STANDARD: str = "cogdep-aifoundry-dev-eus2-claude-sonnet-4-5"
    AI_MODEL_LIGHT: str = "cogdep-aifoundry-dev-eus2-claude-haiku-4-5"
    AZURE_AI_FOUNDRY_ENDPOINT: str = "https://snapistg-scus.azure.sleepnumber.com/anthropic"
    AZURE_AI_FOUNDRY_API_KEY: str = ""
    # Workspace mount for local repo scanning (maps to host ~/Documents/GitHub)
    WORKSPACE_MOUNT_PATH: str = "/workspace"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()


def enforce_secrets() -> None:
    """Validate that secrets are production-strength.

    Called at app startup when ENFORCE_SECRETS=True.
    Raises RuntimeError for weak or missing secrets so the app fails
    fast instead of running with insecure defaults.
    """
    if not settings.ENFORCE_SECRETS:
        return

    errors: list[str] = []
    if settings.JWT_SECRET in _WEAK_SECRETS or len(settings.JWT_SECRET) < 32:
        errors.append(
            "JWT_SECRET must be at least 32 characters and not a default value. "
            "Generate one with: openssl rand -hex 32"
        )
    if settings.OIDC_CLIENT_SECRET in ("mock-oidc-secret", ""):
        errors.append("OIDC_CLIENT_SECRET is still set to the mock default.")

    if errors:
        raise RuntimeError(
            "ENFORCE_SECRETS is enabled but secrets are not production-ready:\n"
            + "\n".join(f"  - {e}" for e in errors)
        )
