import os
from typing import List

from dotenv import load_dotenv


load_dotenv()


class Settings:
    app_name: str = os.getenv("APP_NAME", "AquaGuardian API")
    environment: str = os.getenv("ENVIRONMENT", "development")
    model_version: str = os.getenv("MODEL_VERSION", "rules-mvp-v1")

    @property
    def cors_origins(self) -> List[str]:
        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,http://127.0.0.1:3000,https://aquaguardian.vercel.app",
        )
        return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


settings = Settings()
