from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # API Settings
    app_name: str = "Insurance Underwriting API"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # CORS
    cors_origins: list[str] = ["http://localhost:4200"]
    
    # MongoDB
    mongo_uri: str
    mongo_db_name: str = "underwriting"
    
    # Azure AI Foundry
    foundry_project_connection_string: str
    foundry_agent_id: str
    
    # Azure Key Vault (optional for production)
    key_vault_url: str | None = None
    
    # Telemetry
    applicationinsights_connection_string: str | None = None
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    # Encryption
    encryption_key: str  # 32-byte key for Fernet


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton"""
    return Settings()