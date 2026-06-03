import os
from typing import List

from dotenv import load_dotenv


load_dotenv()


class Settings:
    app_name: str = os.getenv("APP_NAME", "AquaGuardian API")
    environment: str = os.getenv("ENVIRONMENT", "development")
    model_version: str = os.getenv("MODEL_VERSION", "rules-mvp-v1")
    database_url: str = os.getenv("DATABASE_URL", "").strip()
    use_database: bool = os.getenv("USE_DATABASE", "false").strip().lower() in {
        "1", "true", "yes", "on",
    }
    use_ml_model: bool = os.getenv("USE_ML_MODEL", "false").strip().lower() in {
        "1", "true", "yes", "on",
    }
    ml_artifacts_dir: str = os.getenv("ML_ARTIFACTS_DIR", "app/ml/artifacts")

    # Build / version info
    app_version: str = os.getenv("APP_VERSION", "2.0.0")
    git_sha: str = os.getenv("GIT_SHA", "local")
    build_time: str = os.getenv("BUILD_TIME", "local")

    # Observability
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    request_logging: bool = os.getenv("REQUEST_LOGGING", "true").strip().lower() in {
        "1", "true", "yes", "on",
    }

    # JWT
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
    allow_demo_login: bool = os.getenv("ALLOW_DEMO_LOGIN", "true").strip().lower() in {
        "1", "true", "yes", "on",
    }
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    email_provider: str = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    smtp_host: str = os.getenv("SMTP_HOST", "").strip()
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "").strip()
    smtp_password: str = os.getenv("SMTP_PASSWORD", "").strip()
    email_from: str = os.getenv("EMAIL_FROM", "").strip()
    resend_api_key: str = os.getenv("RESEND_API_KEY", "").strip()
    resend_email_from: str = os.getenv("RESEND_EMAIL_FROM", os.getenv("EMAIL_FROM", "")).strip()

    insecure_jwt_secrets = {
        "",
        "change-me-in-production",
        "dev-secret",
        "secret",
        "changeme",
        "password",
    }

    def __init__(self) -> None:
        if self.environment == "production" and self.jwt_secret_key.strip() in self.insecure_jwt_secrets:
            raise RuntimeError("JWT_SECRET_KEY must be configured securely in production")

    @property
    def database_enabled(self) -> bool:
        return self.use_database and bool(self.database_url)

    @property
    def cors_origins(self) -> List[str]:
        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,https://aquaguardian-v2.vercel.app",
        )
        return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


settings = Settings()
