from pydantic_settings import BaseSettings
from typing import Optional, Union
import os

class Settings(BaseSettings):
    # Application Settings
    APP_NAME: str = "IVF Chatbot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database Settings
    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/ivf_chatbot"
    
    # Google Gemini Settings
    GOOGLE_CREDENTIALS_PATH: str = "../google.json"
    GEMINI_MODEL: str = "gemini-2.0-flash-exp"
    
    # File Upload Settings
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: set = {".csv", ".xlsx", ".xls"}
    
    # Session Settings
    SESSION_EXPIRY_HOURS: int = 24
    
    # Security Settings
    CODE_EXECUTION_TIMEOUT: int = 30  # seconds
    MAX_MEMORY_MB: int = 512
    
    # CORS Settings - can be comma-separated string or list
    CORS_ORIGINS: Union[str, list] = "http://localhost:5173,http://localhost:3000"
    
    # Cache Settings
    ENABLE_CACHE: bool = True
    CACHE_TTL_SECONDS: int = 3600
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def get_cors_origins(self) -> list:
        """Parse CORS_ORIGINS into a list."""
        if isinstance(self.CORS_ORIGINS, str):
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
        return self.CORS_ORIGINS

# Create global settings instance
settings = Settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
