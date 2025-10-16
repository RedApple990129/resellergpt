"""
User and authentication models for ResellerGPT.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, EmailStr, Field
from enum import Enum


class UserRole(str, Enum):
    """User role definitions"""
    FREE = "free"
    PREMIUM = "premium"
    ADMIN = "admin"


class MarketplaceConnection(BaseModel):
    """User's connection to a marketplace"""
    marketplace: str = Field(..., description="Marketplace name")
    marketplace_user_id: str = Field(..., description="User's ID on the marketplace")
    username: Optional[str] = Field(None, description="Username on the marketplace")
    email: Optional[str] = Field(None, description="Email on the marketplace")
    full_name: Optional[str] = Field(None, description="Full name on the marketplace")
    area: Optional[str] = Field(None, description="Region/area (us, ca, uk)")
    is_connected: bool = Field(default=True, description="Connection status")
    is_expired: bool = Field(default=False, description="Whether connection is expired")
    last_sync: Optional[datetime] = Field(None, description="Last sync timestamp")
    connection_data: Optional[Dict[str, Any]] = Field(None, description="Additional connection data")


class PSKAccount(BaseModel):
    """PoshSidekick Poshmark account"""
    id: int = Field(..., description="PSK account ID")
    pm_user_id: str = Field(..., description="Poshmark user ID")
    pm_username: str = Field(..., description="Poshmark username")
    pm_email: str = Field(..., description="Poshmark email")
    pm_fullname: str = Field(..., description="Poshmark full name")
    pm_picture: Optional[str] = Field(None, description="Profile picture URL")
    area: str = Field(..., description="Region (us, ca, uk)")
    selected: bool = Field(default=False, description="Whether this account is selected")
    public_closet_display: bool = Field(default=True, description="Public closet display setting")


class UserStats(BaseModel):
    """User statistics from CL and PSK"""
    cl_stats: Optional[Dict[str, Any]] = Field(None, description="Crosslisting stats")
    psk_stats: Optional[Dict[str, Any]] = Field(None, description="PoshSidekick stats")
    credits: Optional[int] = Field(None, description="Available credits")
    used_count: Optional[int] = Field(None, description="Used count")
    total_count: Optional[int] = Field(None, description="Total count")


class UserPreferences(BaseModel):
    """Complete user preferences model"""
    default_layout: str = Field(default="grid", description="Default listing layout")
    auto_generate_titles: bool = Field(default=True, description="Auto-generate titles")
    auto_generate_descriptions: bool = Field(default=True, description="Auto-generate descriptions")
    auto_suggest_prices: bool = Field(default=True, description="Auto-suggest prices")
    preferred_marketplaces: List[str] = Field(default_factory=list, description="Preferred marketplaces")
    description_style: str = Field(default="friendly", description="Description writing style")
    pricing_strategy: str = Field(default="fair_market", description="Default pricing strategy")
    custom_settings: Dict[str, Any] = Field(default_factory=dict, description="Custom user settings")


class UserAuth(BaseModel):
    """User authentication data"""
    user_id: str
    email: EmailStr
    access_token: str
    refresh_token: str
    token_expires_at: datetime
    last_login: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class User(BaseModel):
    """Complete user model with all data from auth API"""
    # Basic info
    user_id: str = Field(..., description="Unique user identifier")
    email: EmailStr = Field(..., description="User email")
    username: Optional[str] = Field(None, description="Display username")
    first_name: Optional[str] = Field(None, description="First name")
    last_name: Optional[str] = Field(None, description="Last name")
    
    # Account details
    role: UserRole = Field(default=UserRole.FREE, description="User role/subscription level")
    is_active: bool = Field(default=True, description="Account active status")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Account creation date")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Last update timestamp")
    
    # Data from auth server
    user_hash: Optional[str] = Field(None, description="User hash from auth server")
    referral_code: Optional[str] = Field(None, description="User's referral code")
    image: Optional[str] = Field(None, description="Profile image URL")
    server_urls: Optional[Dict[str, str]] = Field(None, description="Server URLs from auth")
    
    # Marketplace connections
    marketplace_connections: List[MarketplaceConnection] = Field(default_factory=list, description="Connected marketplaces")
    psk_accounts: List[PSKAccount] = Field(default_factory=list, description="PoshSidekick Poshmark accounts")
    
    # User statistics
    stats: Optional[UserStats] = Field(None, description="User statistics")
    total_listings: int = Field(default=0, description="Total number of listings")
    active_listings: int = Field(default=0, description="Number of active listings")
    total_sales: int = Field(default=0, description="Total number of sales")
    total_revenue: float = Field(default=0.0, description="Total revenue generated")
    
    # User preferences
    preferences: UserPreferences = Field(
        default_factory=UserPreferences,
        description="User preferences and settings"
    )
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
        use_enum_values = True
    
    def get_marketplace_connection(self, marketplace: str) -> Optional[MarketplaceConnection]:
        """Get connection details for a specific marketplace"""
        for connection in self.marketplace_connections:
            if connection.marketplace.lower() == marketplace.lower():
                return connection
        return None
    
    def is_connected_to_marketplace(self, marketplace: str) -> bool:
        """Check if user is connected to a specific marketplace"""
        connection = self.get_marketplace_connection(marketplace)
        return connection is not None and connection.is_connected
    
    def get_selected_psk_account(self) -> Optional[PSKAccount]:
        """Get the selected PSK account"""
        for account in self.psk_accounts:
            if account.selected:
                return account
        return self.psk_accounts[0] if self.psk_accounts else None


class UserSession(BaseModel):
    """User session data"""
    user: User
    auth: UserAuth
    session_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    
    def is_expired(self) -> bool:
        """Check if session is expired"""
        return datetime.now(timezone.utc) > self.expires_at
    
    def is_token_valid(self) -> bool:
        """Check if the access token is still valid"""
        if not self.auth.token_expires_at:
            return False
        return datetime.now(timezone.utc) < self.auth.token_expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON response with complete user data, including backward-compatible fields"""
        # Base structure (current)
        result: Dict[str, Any] = {
            "user_id": self.user.user_id,
            "email": self.user.email,
            "username": self.user.username,
            "first_name": self.user.first_name,
            "last_name": self.user.last_name,
            "user_hash": self.user.user_hash,
            "image": self.user.image,
            "referral_code": self.user.referral_code,
            "server_urls": self.user.server_urls,
            "session_id": self.session_id,
            "expires_at": self.expires_at.isoformat(),
            "role": self.user.role,
            "preferences": self.user.preferences.dict(),
            "marketplace_connections": [
                {
                    "marketplace": conn.marketplace,
                    "marketplace_user_id": conn.marketplace_user_id,
                    "username": conn.username,
                    "email": conn.email,
                    "full_name": conn.full_name,
                    "area": conn.area,
                    "is_connected": conn.is_connected,
                    "is_expired": conn.is_expired,
                    "last_sync": conn.last_sync.isoformat() if conn.last_sync else None
                }
                for conn in self.user.marketplace_connections
            ],
            "psk_accounts": [
                {
                    "id": account.id,
                    "pm_user_id": account.pm_user_id,
                    "pm_username": account.pm_username,
                    "pm_email": account.pm_email,
                    "pm_fullname": account.pm_fullname,
                    "pm_picture": account.pm_picture,
                    "area": account.area,
                    "selected": account.selected,
                    "public_closet_display": account.public_closet_display
                }
                for account in self.user.psk_accounts
            ],
            "stats": {
                "total_listings": self.user.total_listings,
                "active_listings": self.user.active_listings,
                "total_sales": self.user.total_sales,
                "total_revenue": self.user.total_revenue,
                "cl_stats": self.user.stats.cl_stats if self.user.stats else None,
                "psk_stats": self.user.stats.psk_stats if self.user.stats else None,
                "credits": self.user.stats.credits if self.user.stats else None,
                "used_count": self.user.stats.used_count if self.user.stats else None,
                "total_count": self.user.stats.total_count if self.user.stats else None
            }
        }

        # Backward-compatible fields expected by some clients
        # 1) fullName and split server URLs
        full_name = ((self.user.first_name or "") + " " + (self.user.last_name or "")).strip()
        if full_name:
            result["fullName"] = full_name
        if isinstance(self.user.server_urls, dict):
            if "psk_server" in self.user.server_urls:
                result["pskServerUrl"] = self.user.server_urls.get("psk_server")
            if "cl_server" in self.user.server_urls:
                result["clServerUrl"] = self.user.server_urls.get("cl_server")

        # 2) pskPMAccounts in legacy shape
        psk_pm_accounts: List[Dict[str, Any]] = []
        for acc in self.user.psk_accounts:
            psk_pm_accounts.append({
                "id": acc.id,
                "pmUserId": acc.pm_user_id,
                "pmUsername": acc.pm_username,
                "pmEmail": acc.pm_email,
                "pmFullname": acc.pm_fullname,
                "pmPicture": acc.pm_picture,
                "area": acc.area,
                "selected": 1 if acc.selected else 0,
                "publicClosetDisplay": 1 if acc.public_closet_display else 0,
            })
        result["pskPMAccounts"] = psk_pm_accounts

        # 3) clMarketAccounts in legacy nested shape (marketplace -> area -> data)
        cl_market_accounts: Dict[str, Dict[str, Any]] = {}
        for conn in self.user.marketplace_connections:
            market = (conn.marketplace or "").lower()
            area = (conn.area or "").lower() or "us"
            if market not in cl_market_accounts:
                cl_market_accounts[market] = {}
            # Prefer original connection_data if present for exact compatibility
            data = dict(conn.connection_data) if conn.connection_data else {}
            if not data:
                # Minimal fallback mapping per marketplace
                if market == "poshmark":
                    data = {
                        "area": area,
                        "fullname": conn.full_name or "",
                        "username": conn.username or "",
                        "email": conn.email or "",
                        "pmUserId": conn.marketplace_user_id,
                        "userImg": None,
                        "isExpired": 1 if conn.is_expired else 0,
                    }
                elif market == "mercari":
                    data = {
                        "mcrUserId": conn.marketplace_user_id,
                        "name": conn.username or conn.full_name or "",
                        "photo": "",
                        "email": conn.email or "",
                        "isExpired": 1 if conn.is_expired else 0,
                    }
                elif market == "ebay":
                    data = {
                        "id": None,
                        "ebayUserId": conn.marketplace_user_id,
                        "ebayUsername": conn.username or "",
                        "siteId": 0,
                        "refreshToken": "",
                        "isExpired": 1 if conn.is_expired else 0,
                    }
                else:
                    data = {
                        "userId": conn.marketplace_user_id,
                        "username": conn.username or "",
                        "email": conn.email or "",
                        "fullName": conn.full_name or "",
                        "isExpired": 1 if conn.is_expired else 0,
                    }
            # Ensure isExpired is int per legacy
            if "isExpired" in data and isinstance(data["isExpired"], bool):
                data["isExpired"] = 1 if data["isExpired"] else 0
            cl_market_accounts[market][area] = data
        result["clMarketAccounts"] = cl_market_accounts

        return result
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class UserLogin(BaseModel):
    """User login request model"""
    email: EmailStr
    password: str 