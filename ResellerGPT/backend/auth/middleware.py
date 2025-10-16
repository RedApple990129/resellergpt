"""
Authentication Middleware for ResellerGPT

This module provides authentication middleware and utilities
for FastAPI request processing.
"""

import logging
from typing import Optional, Callable
from fastapi import Request, HTTPException, status
from fastapi.security.utils import get_authorization_scheme_param
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response, JSONResponse

from auth.auth_service import get_auth_service, AuthService
from models.user import UserSession

# Setup logging
logger = logging.getLogger(__name__)


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """
    Authentication middleware that validates sessions for protected routes.
    
    This middleware automatically validates user sessions for routes that
    require authentication, and adds user information to the request state.
    """
    
    def __init__(self, app, protected_paths: Optional[list] = None):
        """
        Initialize authentication middleware.
        
        Args:
            app: FastAPI application
            protected_paths: List of path prefixes that require authentication
        """
        super().__init__(app)
        
        # Default protected paths
        self.protected_paths = protected_paths or [
            "/chat",
            "/listings",
            "/inventory", 
            "/conversation",
            "/auth/session",
            "/auth/me",
            "/auth/logout"
        ]
        
        # Paths that don't require authentication
        self.public_paths = [
            "/",
            "/health", 
            "/docs",
            "/openapi.json",
            "/auth/login",
            "/auth/refresh"
        ]
    
    def is_protected_path(self, path: str) -> bool:
        """Check if path requires authentication"""
        # Check if explicitly public
        for public_path in self.public_paths:
            if path.startswith(public_path):
                return False
        
        # Check if protected
        for protected_path in self.protected_paths:
            if path.startswith(protected_path):
                return True
        
        return False
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request through authentication middleware.
        
        Args:
            request: Incoming request
            call_next: Next middleware/endpoint
            
        Returns:
            Response from next middleware/endpoint
        """
        path = request.url.path
        
        # Skip authentication for public paths
        if not self.is_protected_path(path):
            return await call_next(request)
        
        try:
            # Get session from cookie
            session_id = request.cookies.get("session_id")
            
            if not session_id:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        "success": False,
                        "message": "Authentication required",
                        "error_code": "NO_SESSION"
                    }
                )
            
            # Validate session
            auth_service = await get_auth_service()
            session = await auth_service.validate_session(session_id)
            
            if not session:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        "success": False,
                        "message": "Invalid or expired session",
                        "error_code": "INVALID_SESSION"
                    }
                )
            
            # Add user session to request state
            request.state.user_session = session
            request.state.user = session.user
            
            # Continue to next middleware/endpoint
            return await call_next(request)
            
        except Exception as e:
            logger.error(f"Authentication middleware error: {str(e)}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "success": False,
                    "message": "Authentication service error",
                    "error_code": "AUTH_SERVICE_ERROR"
                }
            ) 