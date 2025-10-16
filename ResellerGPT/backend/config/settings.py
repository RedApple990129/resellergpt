"""
Configuration settings for the multi-agent system.
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


def load_environment():
    """Load environment variables from .env file."""
    load_dotenv()


def get_llm(model: str = "gpt-4o-mini", temperature: float = 0):
    """
    Get configured language model instance.
    
    Args:
        model (str): Model name to use
        temperature (float): Temperature setting for the model
        
    Returns:
        ChatOpenAI: Configured language model instance
    """
    return ChatOpenAI(
        model=model, 
        temperature=temperature,
        max_tokens=16000  # Increased to allow complete inventory displays
    )


class Settings:
    """Application settings"""
    
    def __init__(self):
        # Load environment variables
        load_environment()
        
        # OpenAI Configuration
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        
        # Authentication Server Configuration
        self.auth_server = os.getenv("AUTH_SERVER", "https://dev-auth.crosslisting.com")
        self.auth_timeout = int(os.getenv("AUTH_TIMEOUT", "180"))
        
        # Inventory API Server Configuration (from API_Documentation.md)
        self.cl_server = os.getenv("CL_SERVER", "https://app-dev-server.crosslisting.com")
        self.psk_server = os.getenv("PSK_SERVER", "https://tester-server.poshsidekick.com")
        
        # Server Configuration
        self.environment = os.getenv("ENVIRONMENT", "development")
        self.debug = os.getenv("DEBUG", "true").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.host = os.getenv("HOST", "localhost")
        self.port = int(os.getenv("PORT", "8000"))
        
        # CORS Origins for frontend
        self.cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
        
        # Session Configuration
        self.session_expire_hours = int(os.getenv("SESSION_EXPIRE_HOURS", "24"))
        self.token_expire_hours = int(os.getenv("TOKEN_EXPIRE_HOURS", "1"))


# Global settings instance
_settings = None

def get_settings() -> Settings:
    """Get application settings singleton"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Default model configuration
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_TEMPERATURE = 0 