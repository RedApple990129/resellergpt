"""
Authentication Service for ResellerGPT

This module handles authentication with the Crosslisting auth server,
including login, token management, and session handling.
"""

import asyncio
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, Tuple, List
import json
import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config.settings import get_settings
from models.user import (
    User, UserAuth, UserSession, UserLogin, UserPreferences, 
    MarketplaceConnection, PSKAccount, UserStats, UserRole
)

# Setup logging
logger = logging.getLogger(__name__)


class AuthenticationError(Exception):
    """Custom exception for authentication errors"""
    def __init__(self, message: str, status_code: int = None, error_code: str = None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(self.message)


class AuthService:
    """
    Authentication service for handling Crosslisting auth server interactions.
    
    This service manages user authentication, token management, and session handling
    for the ResellerGPT backend.
    """
    
    def __init__(self):
        """Initialize the authentication service"""
        self.settings = get_settings()
        self.auth_server = self.settings.auth_server
        self.client = httpx.AsyncClient(timeout=self.settings.auth_timeout)
        
        # In-memory session store (in production, use Redis or database)
        self.active_sessions: Dict[str, UserSession] = {}
        
        logger.info("AuthService initialized")
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.client.aclose()
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get headers for auth server requests"""
        return {
            "Content-Type": "application/json",
            "x-app-id": "com.ppt.poshsidekick",
            "x-source": "web"
        }
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=8),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError))
    )
    async def _make_auth_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Make a request to the authentication server.
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            data: Request data
            
        Returns:
            Response data
            
        Raises:
            AuthenticationError: For authentication-related errors
        """
        url = f"{self.auth_server}{endpoint}"
        request_headers = self._get_auth_headers()
        
        try:
            logger.info(f"Making {method} request to {url}")
            
            response = await self.client.request(
                method=method,
                url=url,
                json=data,
                headers=request_headers
            )
            
            # Parse response
            try:
                response_data = response.json()
            except json.JSONDecodeError:
                response_data = {"text": response.text}
            
            # Handle errors
            if not response.is_success:
                error_message = response_data.get("message", f"Auth error: {response.status_code}")
                logger.error(f"Auth request failed: {error_message}")
                
                # Map specific error codes
                if response.status_code == 401:
                    raise AuthenticationError("Invalid credentials", 401, "INVALID_CREDENTIALS")
                elif response.status_code == 403:
                    raise AuthenticationError("Account access denied", 403, "ACCESS_DENIED")
                elif response.status_code == 429:
                    raise AuthenticationError("Too many login attempts", 429, "RATE_LIMITED")
                else:
                    raise AuthenticationError(error_message, response.status_code, "AUTH_ERROR")
            
            logger.info(f"Auth request to {url} completed successfully")
            return response_data
            
        except httpx.TimeoutException:
            logger.error(f"Auth request to {url} timed out")
            raise AuthenticationError("Authentication request timed out", error_code="TIMEOUT")
        except httpx.ConnectError:
            logger.error(f"Failed to connect to auth server at {url}")
            raise AuthenticationError("Unable to connect to authentication server", error_code="CONNECTION_ERROR")
    
    def _create_user_from_auth_data(
        self, 
        user_data: Dict[str, Any], 
        psk_accounts: List[Dict[str, Any]], 
        cl_market_accounts: Dict[str, Any]
    ) -> User:
        """
        Create User object from authentication response data.
        
        Args:
            user_data: User data from auth server
            psk_accounts: PSK Poshmark accounts
            cl_market_accounts: Crosslisting marketplace accounts
            
        Returns:
            User object with complete data
        """
        logger.info(f"Creating user from auth data: {user_data.keys()}")
        
        # Extract basic user information
        user_id = str(user_data.get("id"))
        email = user_data.get("email")
        username = user_data.get("username")
        user_hash = user_data.get("userHash")
        image = user_data.get("image")
        referral_code = user_data.get("referralCode")
        
        # Handle fullName or separate first/last names
        full_name = user_data.get("fullName")
        if full_name:
            # Split fullName into first and last names
            name_parts = full_name.split(" ", 1)
            first_name = name_parts[0] if name_parts else ""
            last_name = name_parts[1] if len(name_parts) > 1 else ""
        else:
            first_name = user_data.get("firstName") or user_data.get("first_name") or ""
            last_name = user_data.get("lastName") or user_data.get("last_name") or ""
        
        # Extract server URLs
        server_urls = {
            "psk_server": user_data.get("pskServerUrl"),
            "cl_server": user_data.get("clServerUrl")
        }
        
        # Create PSK accounts list
        psk_account_objects = []
        for psk_account in psk_accounts:
            try:
                psk_obj = PSKAccount(
                    id=psk_account.get("id"),
                    pm_user_id=str(psk_account.get("pmUserId")),
                    pm_username=psk_account.get("pmUsername", ""),
                    pm_email=psk_account.get("pmEmail", ""),
                    pm_fullname=psk_account.get("pmFullname", ""),
                    pm_picture=psk_account.get("pmPicture"),
                    area=psk_account.get("area", "us"),
                    selected=psk_account.get("selected", False),
                    public_closet_display=psk_account.get("publicClosetDisplay", True)
                )
                psk_account_objects.append(psk_obj)
            except Exception as e:
                logger.warning(f"Failed to create PSK account: {e}")
                continue
        
        # Create marketplace connections from new clMarketAccounts structure
        marketplace_connections = []
        
        # Process CL market accounts - new nested structure
        if cl_market_accounts:
            for marketplace, area_accounts in cl_market_accounts.items():
                if not isinstance(area_accounts, dict):
                    continue
                    
                # Each marketplace has areas (us, ca, gb, etc.)
                for area, account_data in area_accounts.items():
                    if not account_data:  # Skip null entries
                        continue
                        
                    try:
                        # Extract marketplace-specific data
                        if marketplace == "poshmark":
                            marketplace_user_id = account_data.get("pmUserId", "")
                            connection_username = account_data.get("username", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = account_data.get("fullname", "")
                        elif marketplace == "mercari":
                            marketplace_user_id = str(account_data.get("mcrUserId", ""))
                            connection_username = account_data.get("name", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = account_data.get("name", "")
                        elif marketplace == "depop":
                            user_info = account_data.get("userInfo", {})
                            marketplace_user_id = str(user_info.get("dpUserId", ""))
                            connection_username = user_info.get("username", "")
                            connection_email = ""
                            connection_full_name = f"{user_info.get('firstName', '')} {user_info.get('lastName', '')}".strip()
                        elif marketplace == "ebay":
                            marketplace_user_id = str(account_data.get("ebayUserId", ""))
                            connection_username = account_data.get("ebayUsername", "")
                            connection_email = ""
                            connection_full_name = ""
                        elif marketplace == "kidizen":
                            marketplace_user_id = str(account_data.get("kzUserId", ""))
                            connection_username = account_data.get("username", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = account_data.get("fullName", "")
                        elif marketplace == "grailed":
                            marketplace_user_id = str(account_data.get("gdUserId", ""))
                            connection_username = account_data.get("gdUsername", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = ""
                        elif marketplace == "vinted":
                            marketplace_user_id = str(account_data.get("vdUserId", ""))
                            connection_username = account_data.get("vdUsername", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = ""
                        else:
                            # Generic handling for other marketplaces
                            marketplace_user_id = str(account_data.get("userId", account_data.get("id", "")))
                            connection_username = account_data.get("username", "")
                            connection_email = account_data.get("email", "")
                            connection_full_name = account_data.get("fullName", account_data.get("name", ""))
                        
                        if marketplace_user_id:  # Only create connection if we have a user ID
                            connection = MarketplaceConnection(
                                marketplace=marketplace,
                                marketplace_user_id=marketplace_user_id,
                                username=connection_username,
                                email=connection_email,
                                full_name=connection_full_name,
                                area=area,
                                is_connected=not account_data.get("isExpired", False),
                                is_expired=account_data.get("isExpired", False),
                                last_sync=None,  # Not provided in auth response
                                connection_data=account_data
                            )
                            marketplace_connections.append(connection)
                            logger.info(f"Created {marketplace} connection for area {area} with user_id {marketplace_user_id}")
                    except Exception as e:
                        logger.warning(f"Failed to create marketplace connection for {marketplace}/{area}: {e}")
                        continue
        
        # Create user statistics from cl and psk objects
        cl_data = user_data.get("cl", {})
        psk_data = user_data.get("psk", {})
        
        stats = UserStats(
            cl_stats=cl_data,
            psk_stats=psk_data,
            credits=cl_data.get("credits"),
            used_count=cl_data.get("usedCount", 0),
            total_count=cl_data.get("totalCount", 0)
        )
        
        # Create default preferences
        preferences = UserPreferences()
        
        # Determine user role
        subscription_type = user_data.get("subscriptionType", "free")
        if subscription_type == "premium":
            role = UserRole.PREMIUM
        elif subscription_type == "admin":
            role = UserRole.ADMIN
        else:
            role = UserRole.FREE
        
        return User(
            user_id=user_id,
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            role=role,
            user_hash=user_hash,
            referral_code=referral_code,
            image=image,
            server_urls=server_urls,
            marketplace_connections=marketplace_connections,
            psk_accounts=psk_account_objects,
            stats=stats,
            preferences=preferences,
            total_listings=cl_data.get("totalCount", 0),
            active_listings=cl_data.get("usedCount", 0),
            total_sales=0,  # Not available in current response
            total_revenue=0.0  # Not available in current response
        )
    
    async def login(self, email: str, password: str) -> UserSession:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: User password
            
        Returns:
            UserSession object with authenticated user data
            
        Raises:
            AuthenticationError: If login fails
        """
        try:
            logger.info(f"Attempting login for user: {email}")
            
            # Prepare login data
            login_data = {
                "username": email,  # API uses 'username' field for email
                "password": password
            }
            
            # Make login request
            response = await self._make_auth_request(
                method="POST",
                endpoint="/userLogin",
                data=login_data
            )
            
            # Check if login was successful
            if not response.get("success"):
                error_msg = response.get("message", "Login failed")
                raise AuthenticationError(error_msg, error_code="LOGIN_FAILED")
            
            # Extract response data
            response_data = response.get("data", {})
            user_data = response_data.get("user", {})
            
            # Extract additional data
            psk_accounts = response_data.get("pskPMAccounts", [])
            cl_market_accounts = response_data.get("clMarketAccounts", {})
            
            # Extract tokens from user object
            access_token = user_data.get("accessToken")
            refresh_token = user_data.get("refreshToken")
            
            if not access_token or not user_data:
                logger.error(f"Missing tokens or user data. AccessToken: {bool(access_token)}, UserData: {bool(user_data)}")
                raise AuthenticationError("Invalid response from auth server", error_code="INVALID_RESPONSE")
            
            # Create user object with complete data
            user = self._create_user_from_auth_data(user_data, psk_accounts, cl_market_accounts)
            
            # Create user auth object
            user_auth = UserAuth(
                user_id=user.user_id,
                email=user.email,
                access_token=access_token,
                refresh_token=refresh_token,
                token_expires_at=datetime.now(timezone.utc) + timedelta(hours=self.settings.token_expire_hours),
                last_login=datetime.now(timezone.utc)
            )
            
            # Create session
            session = UserSession(
                user=user,
                auth=user_auth,
                session_id=f"session_{user.user_id}_{datetime.now(timezone.utc).timestamp()}",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=self.settings.session_expire_hours)
            )
            
            # Store session
            self.active_sessions[session.session_id] = session
            
            logger.info(f"Login successful for user: {email} with {len(user.marketplace_connections)} marketplace connections and {len(user.psk_accounts)} PSK accounts")
            return session
            
        except AuthenticationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during login: {str(e)}")
            raise AuthenticationError("Login failed due to unexpected error", error_code="UNEXPECTED_ERROR")
    
    async def validate_session(self, session_id: str) -> Optional[UserSession]:
        """
        Validate and return session if valid.
        
        Args:
            session_id: Session ID to validate
            
        Returns:
            UserSession if valid, None otherwise
        """
        if not session_id:
            return None
        
        session = self.active_sessions.get(session_id)
        if not session:
            logger.warning(f"Session not found: {session_id}")
            return None
        
        if session.is_expired():
            logger.info(f"Session expired: {session_id}")
            # Clean up expired session
            del self.active_sessions[session_id]
            return None
        
        return session
    
    async def logout(self, session_id: str) -> bool:
        """
        Logout user and cleanup session.
        
        Args:
            session_id: Session ID to logout
            
        Returns:
            True if logout successful, False otherwise
        """
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            del self.active_sessions[session_id]
            logger.info(f"Logout successful for user: {session.user.email}")
            return True
        
        logger.warning(f"Attempted to logout non-existent session: {session_id}")
        return False
    
    async def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        expired_sessions = [
            session_id for session_id, session in self.active_sessions.items()
            if session.is_expired()
        ]
        
        for session_id in expired_sessions:
            del self.active_sessions[session_id]
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")


# Global auth service instance
_auth_service = None

async def get_auth_service() -> AuthService:
    """Get authentication service singleton"""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service

async def cleanup_auth_service():
    """Cleanup authentication service"""
    global _auth_service
    if _auth_service is not None:
        await _auth_service.client.aclose()
        _auth_service = None 