#!/usr/bin/env python3
"""
ResellerGPT Server Startup Script

This script starts the ResellerGPT FastAPI server with proper configuration.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from config.settings import get_settings

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main startup function"""
    try:
        # Load settings
        settings = get_settings()
        
        # Check required environment variables
        if not settings.openai_api_key or settings.openai_api_key == "your_openai_api_key_here":
            logger.error("❌ OPENAI_API_KEY not configured! Please set your OpenAI API key in .env file")
            print("\n🚨 Setup Required:")
            print("1. Create a .env file in the backend directory")
            print("2. Add your OpenAI API key: OPENAI_API_KEY=your_api_key_here")
            print("3. Run the server again")
            sys.exit(1)
        
        logger.info("🚀 Starting ResellerGPT API Server")
        logger.info(f"📊 Environment: {settings.environment}")
        logger.info(f"🔑 OpenAI Model: {settings.openai_model}")
        logger.info(f"🌐 Auth Server: {settings.auth_server}")
        
        # Server configuration
        host = os.getenv("HOST", "0.0.0.0")
        port = int(os.getenv("PORT", "8000"))
        reload = settings.debug and settings.environment == "development"
        
        logger.info(f"🌟 Server will start at http://{host}:{port}")
        logger.info(f"📖 API Documentation: http://{host}:{port}/docs")
        logger.info(f"🔄 Auto-reload: {'enabled' if reload else 'disabled'}")
        
        # Start server
        uvicorn.run(
            "app:app",
            host=host,
            port=port,
            reload=reload,
            log_level=settings.log_level.lower(),
            access_log=True,
            server_header=False,  # Hide server header for security
            date_header=False     # Hide date header for security
        )
        
    except KeyboardInterrupt:
        logger.info("\n👋 Server stopped by user")
    except Exception as e:
        logger.error(f"❌ Failed to start server: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main() 