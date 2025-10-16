"""
Main FastAPI Application for ResellerGPT

This module provides the main FastAPI application that integrates
authentication, agent processing, and all API endpoints.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, Any, Optional, List

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ResellerGPT imports
from api.auth_endpoints import auth_router
from api.chat_endpoints import chat_router
from auth.auth_service import get_auth_service, cleanup_auth_service
from auth.middleware import AuthenticationMiddleware
from config.settings import get_settings

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load settings
settings = get_settings()


# Lifespan manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    logger.info("🚀 Starting ResellerGPT API server")
    
    # Startup
    try:
        # Initialize services
        auth_service = await get_auth_service()
        logger.info("✅ Auth service initialized")
        
        # Validate settings
        if not settings.openai_api_key:
            logger.error("❌ OPENAI_API_KEY not configured!")
            raise RuntimeError("OpenAI API key is required")
        
        logger.info(f"🔑 OpenAI Model: {settings.openai_model}")
        logger.info(f"🌐 Auth Server: {settings.auth_server}")
        logger.info(f"📊 Environment: {settings.environment}")
        
        yield
        
    finally:
        # Shutdown
        logger.info("🛑 Shutting down ResellerGPT API server")
        await cleanup_auth_service()


# Create FastAPI app
app = FastAPI(
    title="ResellerGPT API",
    description="Multi-Agent AI System for Marketplace Listing Optimization",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add authentication middleware
app.add_middleware(AuthenticationMiddleware)

# Include routers
app.include_router(auth_router)
app.include_router(chat_router)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "An internal server error occurred",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status response
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "environment": settings.environment
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug and settings.environment == "development",
        log_level=settings.log_level.lower()
    ) 