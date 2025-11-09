"""
config.py
------------------------------------------------------------
Centralized application configuration for Chimaera.
All values are loaded from the .env file using Pydantic Settings.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from loguru import logger


class Settings(BaseSettings):
    # === Pydantic Base Configuration ===
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ✅ ignore any unknown Docker vars
    )

    # ----------------------------
    # ⚙️ APP CONFIGURATION
    # ----------------------------
    APP_NAME: str = "Chimaera AI Trader"
    APP_VERSION: str = "6.2.0"
    API_PORT: int = 9021
    LOG_LEVEL: str = "info"

    # ----------------------------
    # 🗄️ DATABASE CONFIGURATION
    # ----------------------------
    POSTGRES_USER: str = "chimaera"
    POSTGRES_PASSWORD: str = "chimaera_pw"
    POSTGRES_DB: str = "chimaera"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432

    DATABASE_URL: str = (
        "postgresql+psycopg2://chimaera:chimaera_pw@db:5432/chimaera"
    )

    # ----------------------------
    # 💾 REDIS CONFIGURATION
    # ----------------------------
    REDIS_HOST: str = "cache"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_URL: str = "redis://cache:6379/0"

    # ----------------------------
    # 🧠 AI / STRATEGY CONFIGURATION
    # ----------------------------
    LEARNING_MODEL_PATH: str = "/app/models/learning_model.pkl"
    AUTO_TRADER_ENABLED: bool = True
    AUTO_TRADER_INTERVAL: int = 30
    DERIV_SYMBOL: str = "R_50"
    DERIV_USE_DEMO: bool = True
    DERIV_APP_ID: str = "105411"
    DERIV_API_TOKEN: str = "asXugvcKp88i1AV"
    DERIV_API_URL: str = "wss://ws.derivws.com/websockets/v3"

    # ----------------------------
    # 🌐 CORS / FRONTEND CONFIG
    # ----------------------------
    CORS_ALLOW_ORIGINS: str = (
        "http://localhost:9040,http://127.0.0.1:9040"
    )

    # ----------------------------
    # 🧩 Derived / validation hooks
    # ----------------------------
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def build_database_url(cls, v, values):
        """Rebuild DATABASE_URL from components if missing."""
        if v and "://" in v:
            return v
        user = values.get("POSTGRES_USER", "chimaera")
        pw = values.get("POSTGRES_PASSWORD", "chimaera_pw")
        host = values.get("POSTGRES_HOST", "db")
        port = values.get("POSTGRES_PORT", 5432)
        db = values.get("POSTGRES_DB", "chimaera")
        return f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{db}"

    def model_post_init(self, __context):
        logger.info(f"Loaded {self.APP_NAME} v{self.APP_VERSION}")


# Singleton settings instance
settings = Settings()