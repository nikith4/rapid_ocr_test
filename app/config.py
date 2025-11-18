"""
Configuration settings for RapidOCR service
"""

import os
from typing import Optional

class Settings:
    """Application settings"""
    
    # API Configuration
    API_TITLE: str = "RapidOCR Service"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "Production OCR service using RapidOCR for text extraction from images"
    
    # Server Configuration
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8080"))
    WORKERS: int = int(os.getenv("WORKERS", "1"))
    
    # Authentication
    API_KEY: str = os.getenv("API_KEY", "test-api-key-12345")
    ENABLE_AUTH: bool = os.getenv("ENABLE_AUTH", "true").lower() == "true"
    
    # CORS Settings
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "*").split(",")
    
    # OCR Configuration
    USE_GPU: bool = os.getenv("USE_GPU", "false").lower() == "true"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # APM/Monitoring (Optional)
    APM_ENABLED: bool = os.getenv("APM_ENABLED", "false").lower() == "true"
    APM_SERVICE_NAME: str = os.getenv("APM_SERVICE_NAME", "rapidocr-service")
    APM_SECRET_TOKEN: Optional[str] = os.getenv("APM_SECRET_TOKEN")
    APM_SERVER_URL: Optional[str] = os.getenv("APM_SERVER_URL")
    APM_ENVIRONMENT: str = os.getenv("APM_ENVIRONMENT", "production")
    
    # Sentry (Optional)
    SENTRY_DSN: Optional[str] = os.getenv("SENTRY_DSN")
    SENTRY_ENVIRONMENT: str = os.getenv("SENTRY_ENVIRONMENT", "production")
    SENTRY_TRACES_SAMPLE_RATE: float = float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1"))

settings = Settings()
