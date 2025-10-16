"""
Authentication API Endpoints for ResellerGPT

This module provides FastAPI endpoints for user authentication,
session management, and token handling.
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Depends, status, Cookie, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr

from auth.auth_service import get_auth_service, AuthService, AuthenticationError
from models.user import UserSession, UserLogin

# Setup logging
logger = logging.getLogger(__name__)

# Create router
auth_router = APIRouter(prefix="/auth", tags=["authentication"])

# Security scheme
security = HTTPBearer()


# Request/Response Models
class LoginRequest(BaseModel):
    """Login request model"""
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Login response model"""
    success: bool
    message: str
    session_id: Optional[str] = None
    user: Optional[Dict[str, Any]] = None
    expires_at: Optional[str] = None


class LogoutResponse(BaseModel):
    """Logout response model"""
    success: bool
    message: str


class SessionValidationResponse(BaseModel):
    """Session validation response model"""
    valid: bool
    user: Optional[Dict[str, Any]] = None
    expires_at: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    message: str
    error_code: Optional[str] = None


# Dependency to get current user session
async def get_current_session(
    session_id: Optional[str] = Cookie(None),
    auth_service: AuthService = Depends(get_auth_service)
) -> UserSession:
    """
    Get current user session from cookie.
    
    Args:
        session_id: Session ID from cookie
        auth_service: Authentication service
        
    Returns:
        UserSession object
        
    Raises:
        HTTPException: If session is invalid
    """
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No session found"
        )
    
    session = await auth_service.validate_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    
    return session


@auth_router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Authenticate user with email and password.
    
    Args:
        request: Login request with email and password
        response: FastAPI response for setting cookies
        auth_service: Authentication service
        
    Returns:
        Login response with session information
    """
    try:
        logger.info(f"Login attempt for: {request.email}")
        
        # Authenticate user
        session = await auth_service.login(request.email, request.password)
        
        # Set session cookie
        response.set_cookie(
            key="session_id",
            value=session.session_id,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            expires=session.expires_at
        )
        
        return LoginResponse(
            success=True,
            message="Login successful",
            session_id=session.session_id,
            user=session.to_dict(),
            expires_at=session.expires_at.isoformat()
        )
        
    except AuthenticationError as e:
        logger.warning(f"Login failed for {request.email}: {e.message}")
        raise HTTPException(
            status_code=e.status_code or status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "message": e.message,
                "error_code": e.error_code
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error during login: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "Login failed due to server error",
                "error_code": "SERVER_ERROR"
            }
        )


@auth_router.post("/logout", response_model=LogoutResponse)
async def logout(
    response: Response,
    session_id: Optional[str] = Cookie(None),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Logout user and clear session.
    
    Args:
        response: FastAPI response for clearing cookies
        session_id: Session ID from cookie
        auth_service: Authentication service
        
    Returns:
        Logout response
    """
    try:
        if session_id:
            await auth_service.logout(session_id)
        
        # Clear session cookie
        response.delete_cookie(
            key="session_id",
            httponly=True,
            secure=False,  # Set to True in production
            samesite="lax"
        )
        
        return LogoutResponse(
            success=True,
            message="Logout successful"
        )
        
    except Exception as e:
        logger.error(f"Error during logout: {str(e)}")
        return LogoutResponse(
            success=True,  # Return success even if error (cleanup anyway)
            message="Logout completed"
        )


@auth_router.get("/session", response_model=SessionValidationResponse)
async def validate_session(
    session: UserSession = Depends(get_current_session)
):
    """
    Validate current session and return user information.
    
    Args:
        session: Current user session
        
    Returns:
        Session validation response with user data
    """
    return SessionValidationResponse(
        valid=True,
        user=session.to_dict(),
        expires_at=session.expires_at.isoformat()
    )


@auth_router.get("/me")
async def get_current_user(
    session: UserSession = Depends(get_current_session)
):
    """
    Get current user information.
    
    Args:
        session: Current user session
        
    Returns:
        Current user data
    """
    return {
        "success": True,
        "user": session.to_dict()
    } 