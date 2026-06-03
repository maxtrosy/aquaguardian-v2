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
        "1",
        "true",
        "yes",
        "on",
    }
    use_ml_model: bool = os.getenv("USE_ML_MODEL", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    ml_artifacts_dir: str = os.getenv("ML_ARTIFACTS_DIR", "app/ml/artifacts")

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
