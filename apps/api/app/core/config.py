import os
from typing import List

from dotenv import load_dotenv


load_dotenv()


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    return raw in {"1", "true", "yes", "on"} if raw else default


def with_driver(url: str) -> str:
    """Escribe el driver en la direccion de PostgreSQL.

    Los proveedores entregan postgres:// o postgresql://. SQLAlchemy ya no acepta la
    primera, y para la segunda la version 2.1 paso a buscar psycopg 3, que aqui no se usa.
    """
    for scheme in ("postgres://", "postgresql://"):
        if url.startswith(scheme):
            return "postgresql+psycopg2://" + url[len(scheme):]
    return url


PRODUCTION_NAMES = {"production", "prod"}
LOCAL_NAMES = {"development", "dev", "local", "test"}


class Settings:
    app_name: str = os.getenv("APP_NAME", "AquaGuardian API")
    environment: str = os.getenv("ENVIRONMENT", "development").strip().lower() or "development"
    database_url: str = with_driver(os.getenv("DATABASE_URL", "").strip())
    use_database: bool = _flag("USE_DATABASE", False)
    use_ml_model: bool = _flag("USE_ML_MODEL", False)

    # Build / version info. Render publica el commit en RENDER_GIT_COMMIT.
    app_version: str = os.getenv("APP_VERSION", "2.0.0")
    git_sha: str = os.getenv("GIT_SHA") or os.getenv("RENDER_GIT_COMMIT") or "local"
    build_time: str = os.getenv("BUILD_TIME", "local")

    # Observability
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    request_logging: bool = _flag("REQUEST_LOGGING", True)

    # JWT
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
    allow_demo_login: bool = _flag("ALLOW_DEMO_LOGIN", True)
    # Crear cuentas desde la pantalla de registro. En produccion hay que abrirlo a proposito.
    allow_self_registration: bool = _flag("ALLOW_SELF_REGISTRATION", environment not in PRODUCTION_NAMES)

    # Cabecera con la IP real. Render recibe el trafico por Cloudflare, que la escribe
    # siempre y descarta la que mande el cliente. Vacia = usar la IP de la conexion.
    client_ip_header: str = os.getenv(
        "CLIENT_IP_HEADER", "CF-Connecting-IP" if environment in PRODUCTION_NAMES else ""
    ).strip()

    # Un sensor que no reporta en este tiempo se muestra sin conexion.
    device_offline_after_minutes: int = int(os.getenv("DEVICE_OFFLINE_AFTER_MINUTES", "120"))

    # Email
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
        if self.is_production and self.has_insecure_jwt_secret:
            raise RuntimeError("JWT_SECRET_KEY must be configured securely in production")

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in PRODUCTION_NAMES

    @property
    def is_local(self) -> bool:
        """Solo aqui se aceptan peticiones sin sesion. Un nombre desconocido no cuenta como local."""
        return self.environment.strip().lower() in LOCAL_NAMES

    @property
    def has_insecure_jwt_secret(self) -> bool:
        return self.jwt_secret_key.strip() in self.insecure_jwt_secrets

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
