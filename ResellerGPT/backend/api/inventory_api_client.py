"""
Inventory API Client for ResellerGPT

This module handles communication with the Crosslisting inventory APIs
as documented in API_Documentation.md
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config.settings import get_settings

# Setup logging
logger = logging.getLogger(__name__)


class InventoryAPIError(Exception):
    """Custom exception for inventory API errors"""
    def __init__(self, message: str, status_code: int = None, error_code: str = None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(self.message)


class InventoryAPIClient:
    """
    Client for Crosslisting inventory APIs.
    
    Handles all inventory-related API calls including getting listings,
    updating inventory, and managing marketplace-specific data.
    """
    
    def __init__(self):
        """Initialize the inventory API client"""
        self.settings = get_settings()
        
        # API server URLs from settings (configured via environment)
        self.cl_server = self.settings.cl_server   # CL_TEST_SERVER
        self.psk_server = self.settings.psk_server # PSK_TEST_SERVER
        
        # Create HTTP clients
        self.cl_client = httpx.AsyncClient(
            base_url=self.cl_server,
            timeout=120.0
        )
        self.psk_client = httpx.AsyncClient(
            base_url=self.psk_server,
            timeout=120.0
        )
    
    async def close(self):
        """Close HTTP clients"""
        await self.cl_client.aclose()
        await self.psk_client.aclose()
    
    def _handle_api_response(self, result: Any, endpoint_name: str) -> Dict[str, Any]:
        """
        Handle different API response structures consistently.
        
        Args:
            result: Raw API response (could be list or dict)
            endpoint_name: Name of the API endpoint for logging
            
        Returns:
            Normalized response dictionary
        """
        logger.debug(f"{endpoint_name} response type: {type(result)}")
        
        if isinstance(result, list):
            # API returned a list directly
            logger.info(f"Retrieved {len(result)} items from {endpoint_name} (direct list)")
            return {
                "success": True,
                "data": {
                    "items": result,
                    "total": len(result)
                }
            }
        elif isinstance(result, dict):
            # API returned a dictionary - normalize the structure
            if result.get('data') and isinstance(result['data'], list):
                # Case: {'success': True, 'data': [items...], 'offset': 0, ...}
                # Need to normalize to: {'success': True, 'data': {'items': [...], 'total': N}}
                items = result['data']
                items_count = len(items)
                
                # Create normalized structure
                normalized_result = result.copy()
                normalized_result['data'] = {
                    'items': items,
                    'total': result.get('activeCount', result.get('total', items_count))  # Use activeCount or total if available
                }
                
                logger.info(f"Retrieved {items_count} items from {endpoint_name} (normalized from data array)")
                return normalized_result
                
            elif result.get('data') and isinstance(result['data'], dict):
                # Case: {'success': True, 'data': {'items': [...], 'total': N}}
                items_count = len(result.get('data', {}).get('items', []))
                logger.info(f"Retrieved {items_count} items from {endpoint_name} (already normalized)")
                return result
                
            elif result.get('items'):
                # Case: {'success': True, 'items': [...]}
                items_count = len(result.get('items', []))
                logger.info(f"Retrieved {items_count} items from {endpoint_name} (items at root)")
                return result
            else:
                # Other dict structure
                logger.info(f"Retrieved response from {endpoint_name} (other dict structure)")
                return result
        else:
            # Unexpected response type
            logger.warning(f"Unexpected {endpoint_name} response type: {type(result)}")
            return result
    
    def _get_auth_headers(self, access_token: str, user_id: str = None) -> Dict[str, str]:
        """
        Get authentication headers for API requests.
        
        Args:
            access_token (str): User's access token
            user_id (str): User ID for x-cl-user-id header
            
        Returns:
            Dict[str, str]: Authentication headers
        """
        headers = {
            "authorization": f"Bearer {access_token}",
            "app_version": "72",  # APP_VERSION
            "content-type": "application/json"
        }
        
        if user_id:
            headers["x-cl-user-id"] = user_id
            
        return headers
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def get_inventories(
        self, 
        user_id: str, 
        access_token: str,
        status: str = "active",
        offset: int = 0, 
        limit: int = 20,
        sort_by: str = "date_DESC",
        search_str: str = None,
        market_place: str = None,
        show_action_required: bool = None,
        filter_mode_listed_on: str = None
    ) -> Dict[str, Any]:
        """
        Get all inventories with pagination and filters.
        
        Args:
            user_id (str): User ID
            access_token (str): User's access token
            status (str): Filter by status
            offset (int): Pagination offset
            limit (int): Maximum items to return
            sort_by (str): Sort field
            search_str (str): Search string
            market_place (str): Filter by marketplace
            show_action_required (bool): Show items needing action
            filter_mode_listed_on (str): Filter by listing mode
            
        Returns:
            Dict[str, Any]: API response with inventory items
        """
        try:
            logger.info(f"Getting inventories for user {user_id}, limit={limit}, status={status}")
            
            # Build query parameters (matching ResellerGPT-backend structure)
            params = {
                "userId": user_id,
                "status": status,
                "offset": offset,
                "limit": limit,
                "sortBy": sort_by,
                "searchStr": search_str or "",  # Always include, empty string if None
                "showActionRequired": show_action_required if show_action_required is not None else False,
                "filterModeListedOn": filter_mode_listed_on if filter_mode_listed_on is not None else False
            }
            
            # Add marketplace filter if specified (note: API may need array handling)
            if market_place:
                params["marketPlace"] = market_place
            
            # Make API call
            response = await self.cl_client.get(
                "/getInventories",
                params=params,
                headers=self._get_auth_headers(access_token, user_id)
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Use helper method to handle response consistently
            return self._handle_api_response(result, "getInventories")
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting inventories: {e.response.status_code} - {e.response.text}")
            raise InventoryAPIError(
                f"Failed to get inventories: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error getting inventories: {str(e)}")
            raise InventoryAPIError(f"Failed to get inventories: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def get_active_listings(
        self,
        user_id: str,
        access_token: str,
        offset: int = 0,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Get active listings for a user.
        
        Args:
            user_id (str): User ID
            access_token (str): User's access token
            offset (int): Pagination offset
            limit (int): Maximum items to return
            
        Returns:
            Dict[str, Any]: API response with active listings
        """
        try:
            logger.info(f"Getting active listings for user {user_id}")
            
            params = {
                "userId": user_id,
                "offset": offset,
                "limit": limit
            }
            
            response = await self.cl_client.get(
                "/getActiveListings",
                params=params,
                headers=self._get_auth_headers(access_token, user_id)
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Use helper method to handle response consistently
            return self._handle_api_response(result, "getActiveListings")
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting active listings: {e.response.status_code}")
            raise InventoryAPIError(
                f"Failed to get active listings: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error getting active listings: {str(e)}")
            raise InventoryAPIError(f"Failed to get active listings: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def get_invalid_inventories(
        self,
        user_id: str,
        access_token: str
    ) -> Dict[str, Any]:
        """
        Get invalid inventories that need attention.
        
        Args:
            user_id (str): User ID
            access_token (str): User's access token
            
        Returns:
            Dict[str, Any]: API response with invalid inventory items
        """
        try:
            logger.info(f"Getting invalid inventories for user {user_id}")
            
            params = {"userId": user_id}
            
            response = await self.cl_client.get(
                "/getInvalidInventories",
                params=params,
                headers=self._get_auth_headers(access_token, user_id)
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Use helper method to handle response consistently
            return self._handle_api_response(result, "getInvalidInventories")
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting invalid inventories: {e.response.status_code}")
            raise InventoryAPIError(
                f"Failed to get invalid inventories: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error getting invalid inventories: {str(e)}")
            raise InventoryAPIError(f"Failed to get invalid inventories: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def get_inventory_item_by_id(
        self,
        inventory_id: str,
        access_token: str
    ) -> Dict[str, Any]:
        """
        Get specific inventory item by ID.
        
        Args:
            inventory_id (str): Inventory item ID
            access_token (str): User's access token
            
        Returns:
            Dict[str, Any]: API response with inventory item
        """
        try:
            logger.info(f"Getting inventory item {inventory_id}")
            
            params = {"inventoryId": inventory_id}
            
            response = await self.cl_client.get(
                "/getInventoryItemById",
                params=params,
                headers=self._get_auth_headers(access_token)
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.info(f"Retrieved inventory item {inventory_id}")
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting inventory item: {e.response.status_code}")
            raise InventoryAPIError(
                f"Failed to get inventory item: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error getting inventory item: {str(e)}")
            raise InventoryAPIError(f"Failed to get inventory item: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def find_duplicate_items(
        self,
        user_id: str,
        access_token: str,
        market: str,
        item_id: str
    ) -> Dict[str, Any]:
        """
        Find duplicate items across platforms.
        
        Args:
            user_id (str): User ID
            access_token (str): User's access token
            market (str): Marketplace to check
            item_id (str): Item ID to find duplicates for
            
        Returns:
            Dict[str, Any]: API response with duplicate items
        """
        try:
            logger.info(f"Finding duplicates for item {item_id} in market {market}")
            
            params = {
                "userId": user_id,
                "market": market,
                "itemId": item_id
            }
            
            response = await self.cl_client.get(
                "/findDuplicateItem",
                params=params,
                headers=self._get_auth_headers(access_token, user_id)
            )
            
            response.raise_for_status()
            result = response.json()
            
            duplicates_count = len(result.get('data', {}).get('duplicates', []))
            logger.info(f"Found {duplicates_count} duplicate items")
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error finding duplicates: {e.response.status_code}")
            raise InventoryAPIError(
                f"Failed to find duplicates: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error finding duplicates: {str(e)}")
            raise InventoryAPIError(f"Failed to find duplicates: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def get_poshmark_closets(
        self,
        pm_user_id: str,
        access_token: str,
        sort_by: str = "date",
        max_id: str = None,
        query: str = None
    ) -> Dict[str, Any]:
        """
        Get Poshmark closet items (PSK API).
        
        Args:
            pm_user_id (str): Poshmark user ID
            access_token (str): User's access token
            sort_by (str): Sort order
            max_id (str): For pagination
            query (str): Search query
            
        Returns:
            Dict[str, Any]: API response with Poshmark items
        """
        try:
            logger.info(f"Getting Poshmark closet for user {pm_user_id}")
            
            params = {
                "pmUserId": pm_user_id,
                "sortBy": sort_by
            }
            
            if max_id:
                params["maxId"] = max_id
            if query:
                params["query"] = query
            
            response = await self.psk_client.get(
                "/getPoshmarkClosets",
                params=params,
                headers=self._get_auth_headers(access_token)
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Use helper method to handle response consistently
            return self._handle_api_response(result, "getPoshmarkClosets")
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting Poshmark closet: {e.response.status_code}")
            raise InventoryAPIError(
                f"Failed to get Poshmark closet: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except Exception as e:
            logger.error(f"Error getting Poshmark closet: {str(e)}")
            raise InventoryAPIError(f"Failed to get Poshmark closet: {str(e)}")


# Global client instance
_inventory_client = None

async def get_inventory_client() -> InventoryAPIClient:
    """Get global inventory API client instance"""
    global _inventory_client
    if _inventory_client is None:
        _inventory_client = InventoryAPIClient()
    return _inventory_client 