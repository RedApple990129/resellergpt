"""
Inventory tools for ResellerGPT - Inventory management and UI generation with real API integration.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from contextvars import ContextVar

from api.inventory_api_client import get_inventory_client, InventoryAPIError

# Setup logging
logger = logging.getLogger(__name__)

# Context variable to store user session
_user_session_context: ContextVar[Optional[Any]] = ContextVar('user_session', default=None)


def set_user_session_context(user_session: Any) -> None:
    """Set the user session in context for tools to access"""
    _user_session_context.set(user_session)


def get_user_session_context() -> Optional[Any]:
    """Get the user session from context"""
    return _user_session_context.get()


# Sync wrapper functions for LangGraph compatibility
def get_inventory_items(limit: int = 100, status: str = "all", search_str: str = None, marketplace: str = None) -> Dict:
    """
    Sync wrapper for getting inventory items with real API integration.
    
    Args:
        limit (int): Maximum number of items to return
        status (str): Filter by status (active, sold, stale, all)
        search_str (str): Search string for filtering
        marketplace (str): Filter by specific marketplace
        
    Returns:
        Dict: Inventory items with metadata
    """
    try:
        # Get user session from context
        user_session = get_user_session_context()
        if not user_session:
            logger.warning("No user session available in context, using mock data")
            return _get_mock_inventory_data(limit, status)
        
        # Run async function
        return asyncio.run(_get_inventory_items_async(user_session, limit, status, search_str, marketplace))
        
    except Exception as e:
        logger.error(f"Error in get_inventory_items: {str(e)}")
        return _get_mock_inventory_data(limit, status)


def get_active_listings(limit: int = 100) -> Dict:
    """
    Sync wrapper for getting active listings.
    
    Args:
        limit (int): Maximum items to return
        
    Returns:
        Dict: Active listings data
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            logger.warning("No user session available, using mock data")
            return _get_mock_active_listings(limit)
        
        return asyncio.run(_get_active_listings_async(user_session, limit))
    except Exception as e:
        logger.error(f"Error getting active listings: {str(e)}")
        return _get_mock_active_listings(limit)


def get_invalid_inventories() -> Dict:
    """
    Sync wrapper for getting invalid inventories.
    
    Returns:
        Dict: Invalid inventory items
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            logger.warning("No user session available, using mock data")
            return _get_mock_invalid_inventories()
        
        return asyncio.run(_get_invalid_inventories_async(user_session))
    except Exception as e:
        logger.error(f"Error getting invalid inventories: {str(e)}")
        return _get_mock_invalid_inventories()


def get_inventory_item_details(inventory_id: str) -> Dict:
    """
    Sync wrapper for getting inventory item details.
    
    Args:
        inventory_id (str): ID of the inventory item
        
    Returns:
        Dict: Detailed item information
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "message": "Authentication required"}
        
        return asyncio.run(_get_inventory_item_details_async(user_session, inventory_id))
    except Exception as e:
        logger.error(f"Error getting item details: {str(e)}")
        return {"status": "error", "message": str(e)}


def find_duplicate_items(market: str, item_id: str) -> Dict:
    """
    Sync wrapper for finding duplicate items.
    
    Args:
        market (str): Marketplace to check
        item_id (str): Item ID to find duplicates for
        
    Returns:
        Dict: Duplicate items information
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "message": "Authentication required"}
        
        return asyncio.run(_find_duplicate_items_async(user_session, market, item_id))
    except Exception as e:
        logger.error(f"Error finding duplicates: {str(e)}")
        return {"status": "error", "message": str(e)}


def get_stale_listings(days_threshold: int = 21, limit: int = 100) -> Dict:
    """
    Sync wrapper for getting stale listings.
    
    Args:
        days_threshold (int): Days after which a listing is considered stale
        
    Returns:
        Dict: Stale listings with recommendations
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            logger.warning("No user session available, using mock data")
            return _get_mock_stale_listings(days_threshold)
        
        return asyncio.run(_get_stale_listings_async(user_session, days_threshold, limit))
    except Exception as e:
        logger.error(f"Error getting stale listings: {str(e)}")
        return _get_mock_stale_listings(days_threshold)


# Async implementation functions (the actual API work)
async def _get_inventory_items_async(
    user_session: Any,
    limit: int = 20, 
    status: str = "all",
    search_str: str = None,
    marketplace: str = None
) -> Dict:
    """
    Retrieve inventory items with filtering options using real Crosslisting API.
    
    Args:
        user_session: User session containing auth and user data
        limit (int): Maximum number of items to return
        status (str): Filter by status (active, sold, stale, all)
        search_str (str): Search string for filtering
        marketplace (str): Filter by specific marketplace
        
    Returns:
        Dict: Inventory items with metadata
    """
    try:
        logger.info(f"Getting inventory items for user {user_session.user.user_id}")
        
        # Get API client
        client = await get_inventory_client()
        
        # Check if user has valid auth token
        if not user_session.auth.access_token:
            logger.warning("No access token available, using mock data")
            return _get_mock_inventory_data(limit, status)
        
        # Map status filter to API parameter (fix based on ResellerGPT-backend)
        # API requires status field - never pass None
        if status == "all":
            api_status = "active"  # Get active items, we'll filter on client side for "all"
        else:
            # Map our status values to API expected values
            status_mapping = {
                "active": "active",
                "sold": "sold", 
                "stale": "active",  # Stale is determined by days listed, not status
                "invalid": "invalid"
            }
            api_status = status_mapping.get(status.lower(), "active")  # Default to "active" if unknown
        
        # Call real API with pagination to fetch all items (up to limit)
        try:
            # Implement pagination to fetch all available items
            all_items = []
            current_offset = 0
            items_fetched = 0
            target_items = limit
            api_limit_per_call = 50  # API maximum per call
            total_count = 0
            
            logger.info(f"Starting paginated fetch: target={target_items}, status={api_status}")
            
            while items_fetched < target_items:
                # Calculate batch size (API max is 50)
                batch_size = min(api_limit_per_call, target_items - items_fetched)
                
                logger.info(f"Fetching batch: offset={current_offset}, limit={batch_size}")
                
                # Make API call for this batch
                batch_response = await client.get_inventories(
                    user_id=user_session.user.user_id,
                    access_token=user_session.auth.access_token,
                    status=api_status,
                    offset=current_offset,
                    limit=batch_size,
                    sort_by="date_DESC",
                    search_str=search_str,
                    market_place=marketplace
                )
                
                # Handle different response types (defensive programming)
                if isinstance(batch_response, list):
                    # API returned a list directly
                    batch_items = batch_response
                    success = True
                    if current_offset == 0:  # First call, no total count available
                        total_count = len(batch_items)  # Estimate
                elif isinstance(batch_response, dict):
                    # API returned expected dictionary structure
                    success = batch_response.get('success', False)
                    if not success:
                        logger.warning(f"API call failed at offset {current_offset}")
                        break
                    
                    # Extract items and total count
                    batch_items = batch_response.get('data', {}).get('items', [])
                    if current_offset == 0:  # First call
                        total_count = batch_response.get('data', {}).get('total', 0)
                        # Also check for activeCount if available
                        if batch_response.get('activeCount'):
                            total_count = batch_response.get('activeCount', total_count)
                        logger.info(f"Total items available: {total_count}")
                        
                        # Adjust target if total is less than requested limit
                        if total_count < target_items:
                            target_items = total_count
                            logger.info(f"Adjusted target to {target_items} (available items)")
                else:
                    logger.error(f"Unexpected API response type: {type(batch_response)}")
                    break
                
                # Check if we got any items
                if not batch_items:
                    logger.info(f"No more items available at offset {current_offset}")
                    break
                
                # Add items to our collection
                all_items.extend(batch_items)
                items_fetched += len(batch_items)
                current_offset += len(batch_items)
                
                logger.info(f"Fetched {len(batch_items)} items, total so far: {items_fetched}")
                
                # If we got fewer items than requested, we've reached the end
                if len(batch_items) < batch_size:
                    logger.info(f"Received {len(batch_items)} < {batch_size}, reached end of data")
                    break
            
            # Create final response structure
            api_response = {
                "success": True,
                "data": {
                    "items": all_items,
                    "total": total_count
                },
                "fetched_count": items_fetched,
                "requested_limit": limit,
                "pagination_complete": items_fetched >= total_count or items_fetched >= target_items
            }
            
            logger.info(f"Pagination complete: fetched {items_fetched}/{total_count} items")
            
            # Handle different response types (defensive programming)
            if isinstance(api_response, list):
                # API returned a list directly
                logger.info(f"API returned direct list with {len(api_response)} items")
                api_items = api_response
                total_count = len(api_response)
                success = True
            elif isinstance(api_response, dict):
                # API returned expected dictionary structure
                success = api_response.get('success', False)
                if not success:
                    logger.warning("API call was not successful, falling back to mock data")
                    return _get_mock_inventory_data(limit, status)
                
                # Process API response
                api_items = api_response.get('data', {}).get('items', [])
                total_count = api_response.get('data', {}).get('total', len(api_items))
            else:
                logger.error(f"Unexpected API response type: {type(api_response)}")
                return _get_mock_inventory_data(limit, status)
            
            # Transform API data to our format
            transformed_items = []
            for item in api_items:
                transformed_item = _transform_api_item_to_standard_format(item)
                transformed_items.append(transformed_item)
            
            # Calculate summary statistics
            summary = _calculate_inventory_summary(transformed_items)
            
            return {
                "status": "success",
                "source": "api",
                "items": transformed_items,
                "total_count": total_count,
                "filters_applied": {
                    "status": status, 
                    "limit": limit,
                    "search": search_str,
                    "marketplace": marketplace
                },
                "summary": summary,
                "api_response_metadata": {
                    "timestamp": datetime.now().isoformat(),
                    "user_id": user_session.user.user_id,
                    "api_status": api_status
                },
                "display_instruction": f"🚨 CRITICAL: Show ALL {len(transformed_items)} items in a complete table. User wants to see EVERY item, not just examples. Display the complete dataset."
            }
            
        except InventoryAPIError as e:
            logger.error(f"Inventory API error: {e.message}")
            # Fall back to mock data with error info
            result = _get_mock_inventory_data(limit, status)
            result["status"] = "fallback"
            result["api_error"] = e.message
            return result
            
    except Exception as e:
        logger.error(f"Error getting inventory items: {str(e)}")
        # Return mock data as fallback
        result = _get_mock_inventory_data(limit, status)
        result["status"] = "error"
        result["error"] = str(e)
        return result


async def _get_active_listings_async(user_session: Any, limit: int = 100) -> Dict:
    """
    Get active listings using real API.
    
    Args:
        user_session: User session with auth data
        limit (int): Maximum items to return
        
    Returns:
        Dict: Active listings data
    """
    try:
        logger.info(f"Getting active listings for user {user_session.user.user_id}")
        
        client = await get_inventory_client()
        
        if not user_session.auth.access_token:
            return _get_mock_active_listings(limit)
        
        try:
            # Implement pagination to fetch all active listings
            all_items = []
            current_offset = 0
            items_fetched = 0
            target_items = limit
            api_limit_per_call = 50  # API maximum per call
            total_count = 0
            
            logger.info(f"Starting paginated fetch for active listings: target={target_items}")
            
            while items_fetched < target_items:
                # Calculate batch size (API max is 50)
                batch_size = min(api_limit_per_call, target_items - items_fetched)
                
                logger.info(f"Fetching active listings batch: offset={current_offset}, limit={batch_size}")
                
                # Make API call for this batch
                batch_response = await client.get_active_listings(
                    user_id=user_session.user.user_id,
                    access_token=user_session.auth.access_token,
                    offset=current_offset,
                    limit=batch_size
                )
                
                # Handle different response types (defensive programming)
                if isinstance(batch_response, list):
                    # API returned a list directly
                    batch_items = batch_response
                    success = True
                    if current_offset == 0:  # First call, no total count available
                        total_count = len(batch_items)  # Estimate
                elif isinstance(batch_response, dict) and batch_response.get('success', False):
                    # API returned expected dictionary structure
                    batch_items = batch_response.get('data', {}).get('items', [])
                    if current_offset == 0:  # First call
                        total_count = batch_response.get('data', {}).get('total', 0)
                        # Adjust target if total is less than requested limit
                        if total_count < target_items:
                            target_items = total_count
                            logger.info(f"Adjusted active listings target to {target_items}")
                else:
                    logger.warning(f"Active listings API call failed at offset {current_offset}")
                    break
                
                # Check if we got any items
                if not batch_items:
                    logger.info(f"No more active listings available at offset {current_offset}")
                    break
                
                # Add items to our collection
                all_items.extend(batch_items)
                items_fetched += len(batch_items)
                current_offset += len(batch_items)
                
                logger.info(f"Fetched {len(batch_items)} active listings, total so far: {items_fetched}")
                
                # If we got fewer items than requested, we've reached the end
                if len(batch_items) < batch_size:
                    logger.info(f"Received {len(batch_items)} < {batch_size}, reached end of active listings")
                    break
            
            # Transform all items
            transformed_items = [_transform_api_item_to_standard_format(item) for item in all_items]
            
            return {
                "status": "success",
                "source": "api",
                "active_listings": transformed_items,
                "count": len(transformed_items),
                "total_available": total_count,
                "fetched_count": items_fetched,
                "pagination_complete": items_fetched >= total_count or items_fetched >= target_items,
                "summary": _calculate_inventory_summary(transformed_items)
            }
                
        except InventoryAPIError as e:
            logger.error(f"Error getting active listings: {e.message}")
            result = _get_mock_active_listings(limit)
            result["api_error"] = e.message
            return result
            
    except Exception as e:
        logger.error(f"Error in get_active_listings: {str(e)}")
        return _get_mock_active_listings(limit)


async def _get_invalid_inventories_async(user_session: Any) -> Dict:
    """
    Get invalid inventories that need attention using real API.
    
    Args:
        user_session: User session with auth data
        
    Returns:
        Dict: Invalid inventory items
    """
    try:
        logger.info(f"Getting invalid inventories for user {user_session.user.user_id}")
        
        client = await get_inventory_client()
        
        if not user_session.auth.access_token:
            return _get_mock_invalid_inventories()
        
        try:
            api_response = await client.get_invalid_inventories(
                user_id=user_session.user.user_id,
                access_token=user_session.auth.access_token
            )
            
            # Handle different response types (defensive programming)
            if isinstance(api_response, list):
                # API returned a list directly
                items = api_response
                transformed_items = [_transform_api_item_to_standard_format(item) for item in items]
                
                return {
                    "status": "success",
                    "source": "api",
                    "invalid_items": transformed_items,
                    "count": len(transformed_items),
                    "recommendations": _generate_fix_recommendations(transformed_items)
                }
            elif isinstance(api_response, dict) and api_response.get('success', False):
                items = api_response.get('data', {}).get('items', [])
                transformed_items = [_transform_api_item_to_standard_format(item) for item in items]
                
                return {
                    "status": "success",
                    "source": "api",
                    "invalid_items": transformed_items,
                    "count": len(transformed_items),
                    "recommendations": _generate_fix_recommendations(transformed_items)
                }
            else:
                return _get_mock_invalid_inventories()
                
        except InventoryAPIError as e:
            logger.error(f"Error getting invalid inventories: {e.message}")
            result = _get_mock_invalid_inventories()
            result["api_error"] = e.message
            return result
            
    except Exception as e:
        logger.error(f"Error in get_invalid_inventories: {str(e)}")
        return _get_mock_invalid_inventories()


async def _get_inventory_item_details_async(user_session: Any, inventory_id: str) -> Dict:
    """
    Get detailed information for a specific inventory item.
    
    Args:
        user_session: User session with auth data
        inventory_id (str): ID of the inventory item
        
    Returns:
        Dict: Detailed item information
    """
    try:
        logger.info(f"Getting details for inventory item {inventory_id}")
        
        client = await get_inventory_client()
        
        if not user_session.auth.access_token:
            return {"status": "error", "message": "Authentication required"}
        
        try:
            api_response = await client.get_inventory_item_by_id(
                inventory_id=inventory_id,
                access_token=user_session.auth.access_token
            )
            
            # Handle different response types (defensive programming)
            if isinstance(api_response, list):
                # For single item requests, a list response is unexpected but handle it
                if api_response:
                    item = api_response[0]  # Take first item
                    transformed_item = _transform_api_item_to_standard_format(item)
                    
                    return {
                        "status": "success",
                        "source": "api",
                        "item": transformed_item,
                        "raw_api_data": item
                    }
                else:
                    return {"status": "error", "message": "Empty response"}
            elif isinstance(api_response, dict) and api_response.get('success', False):
                item = api_response.get('data', {}).get('item', {})
                transformed_item = _transform_api_item_to_standard_format(item)
                
                return {
                    "status": "success",
                    "source": "api",
                    "item": transformed_item,
                    "raw_api_data": item  # Include raw data for debugging
                }
            else:
                return {
                    "status": "error", 
                    "message": "Item not found or API error"
                }
                
        except InventoryAPIError as e:
            logger.error(f"Error getting item details: {e.message}")
            return {
                "status": "error",
                "message": f"API error: {e.message}",
                "error_code": e.error_code
            }
            
    except Exception as e:
        logger.error(f"Error in get_inventory_item_details: {str(e)}")
        return {"status": "error", "message": str(e)}


async def _find_duplicate_items_async(
    user_session: Any, 
    market: str, 
    item_id: str
) -> Dict:
    """
    Find duplicate items across platforms.
    
    Args:
        user_session: User session with auth data
        market (str): Marketplace to check
        item_id (str): Item ID to find duplicates for
        
    Returns:
        Dict: Duplicate items information
    """
    try:
        logger.info(f"Finding duplicates for item {item_id} in market {market}")
        
        client = await get_inventory_client()
        
        if not user_session.auth.access_token:
            return {"status": "error", "message": "Authentication required"}
        
        try:
            api_response = await client.find_duplicate_items(
                user_id=user_session.user.user_id,
                access_token=user_session.auth.access_token,
                market=market,
                item_id=item_id
            )
            
            # Handle different response types (defensive programming)
            if isinstance(api_response, list):
                # API returned duplicates as a list directly
                duplicates = api_response
                
                return {
                    "status": "success",
                    "source": "api",
                    "duplicates": duplicates,
                    "count": len(duplicates),
                    "original_item": item_id,
                    "market": market,
                    "recommendations": _generate_duplicate_recommendations(duplicates)
                }
            elif isinstance(api_response, dict) and api_response.get('success', False):
                duplicates = api_response.get('data', {}).get('duplicates', [])
                
                return {
                    "status": "success",
                    "source": "api",
                    "duplicates": duplicates,
                    "count": len(duplicates),
                    "original_item": item_id,
                    "market": market,
                    "recommendations": _generate_duplicate_recommendations(duplicates)
                }
            else:
                return {
                    "status": "success",
                    "duplicates": [],
                    "count": 0,
                    "message": "No duplicates found"
                }
                
        except InventoryAPIError as e:
            logger.error(f"Error finding duplicates: {e.message}")
            return {
                "status": "error",
                "message": f"API error: {e.message}"
            }
            
    except Exception as e:
        logger.error(f"Error in find_duplicate_items: {str(e)}")
        return {"status": "error", "message": str(e)}


async def _get_stale_listings_async(user_session: Any, days_threshold: int = 21, limit: int = 100) -> Dict:
    """
    Identify stale listings that need attention using real inventory data.
    
    Args:
        user_session: User session with auth data
        days_threshold (int): Days after which a listing is considered stale
        
    Returns:
        Dict: Stale listings with recommendations
    """
    try:
        # Get all inventory items
        inventory_result = await _get_inventory_items_async(user_session, limit=limit)
        
        if inventory_result.get("status") != "success":
            return _get_mock_stale_listings(days_threshold)
        
        items = inventory_result.get("items", [])
        
        # Filter for stale items
        stale_items = []
        for item in items:
            days_listed = item.get("days_listed", 0)
            if days_listed >= days_threshold and item.get("status") == "active":
                stale_item = item.copy()
                stale_item["recommendations"] = _generate_stale_recommendations(item, days_listed)
                stale_item["urgency"] = _calculate_urgency(days_listed, days_threshold)
                stale_items.append(stale_item)
        
        return {
            "status": "success",
            "source": inventory_result.get("source", "api"),
            "stale_items": stale_items,
            "threshold_days": days_threshold,
            "total_stale": len(stale_items),
            "recommendations": {
                "immediate_action": f"{len(stale_items)} items need attention",
                "suggested_actions": [
                    "Price adjustment (10-20% reduction)",
                    "Photo refresh with new angles", 
                    "Cross-list to additional platforms",
                    "Bundle with similar items",
                    "Update title/description with trending keywords"
                ],
                "priority_items": sorted(stale_items, key=lambda x: x.get("days_listed", 0), reverse=True)[:5]
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting stale listings: {str(e)}")
        return _get_mock_stale_listings(days_threshold)


def generate_inventory_ui(items: List[Dict], layout: str = "grid", user_preferences: Dict = None) -> Dict:
    """
    Generate dynamic UI for inventory display based on user preferences.
    
    Args:
        items (List[Dict]): Inventory items to display
        layout (str): Layout type (grid, table, card)
        user_preferences (Dict): Stored user UI preferences
        
    Returns:
        Dict: UI component structure and data
    """
    ui_layouts = {
        "grid": {
            "component": "InventoryGrid",
            "columns": 3,
            "show_images": True,
            "compact": False,
            "features": ["quick_actions", "image_preview", "status_badges"]
        },
        "table": {
            "component": "InventoryTable", 
            "columns": ["title", "price", "status", "days_listed", "platforms", "actions"],
            "sortable": True,
            "compact": True,
            "features": ["sorting", "filtering", "bulk_actions"]
        },
        "card": {
            "component": "InventoryCards",
            "card_size": "medium",
            "show_stats": True,
            "compact": False,
            "features": ["detailed_stats", "platform_icons", "action_buttons"]
        }
    }
    
    # Calculate display metrics
    total_items = len(items)
    total_value = sum(item.get("listed_price", 0) for item in items)
    avg_days_listed = sum(item.get("days_listed", 0) for item in items) / max(total_items, 1)
    
    return {
        "status": "success",
        "layout_type": layout,
        "ui_config": ui_layouts.get(layout, ui_layouts["grid"]),
        "items_data": items,
        "display_metrics": {
            "total_items": total_items,
            "total_value": total_value,
            "avg_days_listed": round(avg_days_listed, 1)
        },
        "actions": [
            {"label": "Edit", "action": "edit_item", "icon": "pencil", "color": "blue"},
            {"label": "Relist", "action": "relist_item", "icon": "refresh", "color": "green"},
            {"label": "Price Update", "action": "update_price", "icon": "dollar", "color": "orange"},
            {"label": "Mark Sold", "action": "mark_sold", "icon": "check", "color": "green"},
            {"label": "Delete", "action": "delete_item", "icon": "trash", "color": "red"}
        ],
        "ui_feedback_prompt": {
            "question": "How's this layout working for you?",
            "options": ["Perfect!", "Good for now", "Could be better"],
            "feedback_id": f"ui_feedback_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        },
        "user_preferences": user_preferences or {}
    }


def store_ui_preference(feedback: str, layout: str, context: Dict) -> Dict:
    """
    Store user UI preference feedback for future interface generation.
    
    Args:
        feedback (str): User feedback (Perfect!, Good for now, Could be better)
        layout (str): Layout that was shown
        context (Dict): Context about the interaction
        
    Returns:
        Dict: Confirmation and updated preferences
    """
    # TODO: Implement actual preference storage (Redis/database)
    preference_weights = {
        "Perfect!": 1.0,
        "Good for now": 0.5,
        "Could be better": -1.0
    }
    
    return {
        "status": "success",
        "feedback_recorded": feedback,
        "layout_preference": layout,
        "weight_applied": preference_weights.get(feedback, 0),
        "context": context,
        "updated_preferences": {
            "preferred_layout": layout if feedback == "Perfect!" else "adaptive",
            "layout_scores": {
                "grid": 0.8 if layout == "grid" and feedback == "Perfect!" else 0.3,
                "table": 0.6,
                "card": 0.4
            },
            "last_updated": datetime.now().isoformat()
        },
        "next_recommendation": "Will use preferred layout for future displays" if feedback == "Perfect!" else "Will continue to adapt based on usage patterns"
    }


def generate_inventory_analytics(items: List[Dict]) -> Dict:
    """
    Generate analytics and insights from inventory data.
    
    Args:
        items (List[Dict]): Inventory items to analyze
        
    Returns:
        Dict: Analytics data and insights
    """
    if not items:
        return {
            "status": "success",
            "summary": {"total_items": 0, "message": "No items to analyze"},
            "insights": [],
            "recommendations": []
        }
    
    # Calculate comprehensive analytics
    total_items = len(items)
    active_items = sum(1 for item in items if item.get("status") == "active")
    sold_items = sum(1 for item in items if item.get("status") == "sold")
    
    total_value = sum(item.get("listed_price", 0) for item in items)
    total_cost = sum(item.get("cost", 0) for item in items)
    potential_profit = total_value - total_cost
    
    # Platform distribution
    platform_counts = {}
    for item in items:
        platforms = item.get("platforms", [])
        for platform in platforms:
            platform_counts[platform] = platform_counts.get(platform, 0) + 1
    
    # Brand analysis
    brand_performance = {}
    for item in items:
        brand = item.get("brand", "Unknown")
        if brand not in brand_performance:
            brand_performance[brand] = {"count": 0, "avg_price": 0, "total_value": 0}
        brand_performance[brand]["count"] += 1
        brand_performance[brand]["total_value"] += item.get("listed_price", 0)
    
    for brand in brand_performance:
        if brand_performance[brand]["count"] > 0:
            brand_performance[brand]["avg_price"] = (
                brand_performance[brand]["total_value"] / brand_performance[brand]["count"]
            )
    
    # Generate insights
    insights = _generate_analytics_insights(items, brand_performance, platform_counts)
    recommendations = _generate_analytics_recommendations(items, brand_performance)
    
    return {
        "status": "success",
        "summary": {
            "total_items": total_items,
            "active_listings": active_items,
            "sold_items": sold_items,
            "sell_through_rate": round((sold_items / max(total_items, 1)) * 100, 1),
            "avg_days_listed": sum(item.get("days_listed", 0) for item in items) / max(total_items, 1),
            "total_value": total_value,
            "total_cost": total_cost,
            "potential_profit": potential_profit,
            "profit_margin": round((potential_profit / max(total_value, 1)) * 100, 1)
        },
        "platform_distribution": platform_counts,
        "brand_performance": dict(sorted(brand_performance.items(), key=lambda x: x[1]["avg_price"], reverse=True)),
        "insights": insights,
        "recommendations": recommendations
    }


# Helper functions for data transformation and mock data

def _safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert a value to float, handling empty strings and None"""
    if value is None or value == '' or value == 'None':
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def _safe_parse_platforms(platforms_str: str) -> List[str]:
    """Safely parse platforms string (JSON array) to list"""
    if not platforms_str or platforms_str == '[]':
        return []
    try:
        import json
        if isinstance(platforms_str, str):
            return json.loads(platforms_str)
        elif isinstance(platforms_str, list):
            return platforms_str
        else:
            return []
    except (json.JSONDecodeError, TypeError):
        return []


def _transform_api_item_to_standard_format(api_item: Dict) -> Dict:
    """Transform API item format to our standard format"""
    # Map API fields to our standard format based on API_Documentation.md structure
    return {
        "item_id": api_item.get("inventoryId") or api_item.get("id") or api_item.get("invenId"),
        "title": api_item.get("title") or api_item.get("primaryDetails", {}).get("title"),
        "brand": api_item.get("brand") or api_item.get("primaryDetails", {}).get("brand"),
        "size": api_item.get("size"),
        "color": api_item.get("color") or api_item.get("primaryDetails", {}).get("primaryColor") or api_item.get("primaryColor"),
        "condition": api_item.get("condition") or api_item.get("primaryDetails", {}).get("condition") or api_item.get("itemCondition"),
        "cost": _safe_float(api_item.get("costPrice")) or _safe_float(api_item.get("secondaryDetails", {}).get("costPrice")),
        "listed_price": _safe_float(api_item.get("listingPrice")) or _safe_float(api_item.get("primaryDetails", {}).get("listingPrice")),
        "status": api_item.get("status", "unknown"),
        "platforms": _safe_parse_platforms(api_item.get("listedMarkets", "[]")),
        "incomplete_platforms": _safe_parse_platforms(api_item.get("incompleteMarkets", "[]")),
        "photos": api_item.get("photos", []) or api_item.get("assetNames", []),
        "thumbnails": api_item.get("thumbnails", []),
        "thumbnail_url": api_item.get("thumbnailUrl"),
        "date_listed": api_item.get("dateCreated") or api_item.get("createdAt"),
        "days_listed": _calculate_days_listed(api_item.get("dateCreated") or api_item.get("createdAt")),
        "views": api_item.get("views", 0),
        "watchers": api_item.get("watchers", 0),
        "messages": api_item.get("messages", 0),
        "sold_date": api_item.get("soldDate"),
        "sold_platform": api_item.get("soldPlatform"),
        "origin_price": _safe_float(api_item.get("originPrice")),
        "sold_price": _safe_float(api_item.get("soldPrice")),
        "currency": api_item.get("currencyCode", "USD"),
        "sku": api_item.get("sku"),
        "upc": api_item.get("upc"),
        "tags": api_item.get("tags", []) if isinstance(api_item.get("tags"), list) else [],
        "description": api_item.get("description"),
        "raw_api_data": api_item  # Keep original for reference
    }


def _calculate_days_listed(date_created: str) -> int:
    """Calculate days since item was listed"""
    if not date_created:
        return 0
    try:
        # Handle different date formats
        if 'T' in date_created:
            created_date = datetime.fromisoformat(date_created.replace('Z', '+00:00'))
        else:
            created_date = datetime.strptime(date_created, "%Y-%m-%d")
        return (datetime.now(created_date.tzinfo or datetime.now().astimezone().tzinfo) - created_date).days
    except:
        return 0


def _calculate_inventory_summary(items: List[Dict]) -> Dict:
    """Calculate summary statistics for inventory items"""
    if not items:
        return {"active_listings": 0, "stale_listings": 0, "total_value": 0, "total_cost": 0}
    
    return {
        "active_listings": sum(1 for item in items if item.get("status") == "active"),
        "stale_listings": sum(1 for item in items if item.get("days_listed", 0) > 21),
        "sold_listings": sum(1 for item in items if item.get("status") == "sold"),
        "total_value": sum(item.get("listed_price", 0) for item in items),
        "total_cost": sum(item.get("cost", 0) for item in items)
    }


def _generate_stale_recommendations(item: Dict, days_listed: int) -> List[str]:
    """Generate specific recommendations for stale items"""
    recommendations = []
    
    if days_listed > 30:
        recommendations.append("Consider reducing price by 15-20%")
        recommendations.append("Update with fresh photos from different angles")
    elif days_listed > 21:
        recommendations.append("Consider reducing price by 10%")
        recommendations.append("Refresh listing with updated description")
    
    platforms = item.get("platforms", [])
    if len(platforms) < 3:
        recommendations.append("Cross-list to additional platforms")
    
    if item.get("views", 0) < 10:
        recommendations.append("Update title with trending keywords")
    
    return recommendations


def _calculate_urgency(days_listed: int, threshold: int) -> str:
    """Calculate urgency level for stale items"""
    if days_listed > threshold * 2:
        return "high"
    elif days_listed > threshold * 1.5:
        return "medium"
    else:
        return "low"


def _generate_analytics_insights(items: List[Dict], brand_performance: Dict, platform_counts: Dict) -> List[str]:
    """Generate insights from analytics data"""
    insights = []
    
    # Brand insights
    if brand_performance:
        top_brand = max(brand_performance.items(), key=lambda x: x[1]["avg_price"])
        insights.append(f"{top_brand[0]} items show highest average prices (${top_brand[1]['avg_price']:.2f})")
    
    # Platform insights
    if platform_counts:
        top_platform = max(platform_counts.items(), key=lambda x: x[1])
        insights.append(f"{top_platform[0]} is your most used platform ({top_platform[1]} items)")
    
    # Performance insights
    active_items = [item for item in items if item.get("status") == "active"]
    if active_items:
        avg_days = sum(item.get("days_listed", 0) for item in active_items) / len(active_items)
        insights.append(f"Active items average {avg_days:.1f} days listed")
    
    return insights


def _generate_analytics_recommendations(items: List[Dict], brand_performance: Dict) -> List[str]:
    """Generate recommendations from analytics data"""
    recommendations = []
    
    if brand_performance:
        top_brands = sorted(brand_performance.items(), key=lambda x: x[1]["avg_price"], reverse=True)[:3]
        if top_brands:
            recommendations.append(f"Focus sourcing on high-value brands: {', '.join([b[0] for b in top_brands])}")
    
    stale_count = sum(1 for item in items if item.get("days_listed", 0) > 21)
    if stale_count > 0:
        recommendations.append(f"Review pricing on {stale_count} stale listings")
    
    low_platform_items = [item for item in items if len(item.get("platforms", [])) < 2]
    if low_platform_items:
        recommendations.append(f"Cross-list {len(low_platform_items)} items to more platforms")
    
    return recommendations


# Mock data functions (fallbacks when API is unavailable)

def _get_mock_inventory_data(limit: int, status: str) -> Dict:
    """Generate mock inventory data as fallback"""
    mock_items = [
        {
            "item_id": "inv_001",
            "title": "Nike Air Max 270 Men's Size 9",
            "brand": "Nike",
            "size": "9",
            "color": "White/Red",
            "condition": "Good",
            "cost": 45.00,
            "listed_price": 85.00,
            "status": "active",
            "platforms": ["ebay", "poshmark"],
            "photos": ["photo1.jpg", "photo2.jpg"],
            "date_listed": "2024-01-10",
            "days_listed": 5,
            "views": 23,
            "watchers": 3,
            "messages": 1
        },
        {
            "item_id": "inv_002", 
            "title": "Adidas Hoodie Large Gray",
            "brand": "Adidas",
            "size": "L",
            "color": "Gray",
            "condition": "Like New",
            "cost": 25.00,
            "listed_price": 55.00,
            "status": "stale",
            "platforms": ["mercari", "depop"],
            "photos": ["photo3.jpg"],
            "date_listed": "2023-12-20",
            "days_listed": 26,
            "views": 45,
            "watchers": 2,
            "messages": 0
        }
    ]
    
    # Filter by status
    if status != "all":
        filtered_items = [item for item in mock_items if item["status"] == status]
    else:
        filtered_items = mock_items
    
    return {
        "status": "mock",
        "source": "fallback",
        "items": filtered_items[:limit],
        "total_count": len(filtered_items),
        "filters_applied": {"status": status, "limit": limit},
        "summary": _calculate_inventory_summary(filtered_items)
    }


def _get_mock_active_listings(limit: int = 100) -> Dict:
    """Mock active listings data"""
    active_items = [item for item in _get_mock_inventory_data(limit, "all")["items"] if item["status"] == "active"]
    return {
        "status": "mock",
        "source": "fallback",
        "active_listings": active_items,
        "count": len(active_items),
        "summary": _calculate_inventory_summary(active_items)
    }


def _get_mock_invalid_inventories() -> Dict:
    """Mock invalid inventories data"""
    return {
        "status": "mock",
        "source": "fallback",
        "invalid_items": [],
        "count": 0,
        "message": "No invalid items found"
    }


def _get_mock_stale_listings(days_threshold: int) -> Dict:
    """Mock stale listings data"""
    stale_items = [
        {
            "item_id": "inv_002",
            "title": "Adidas Hoodie Large Gray", 
            "days_listed": 26,
            "views": 45,
            "watchers": 2,
            "messages": 0,
            "recommendations": [
                "Consider reducing price by 10-15%",
                "Refresh listing with new photos",
                "Cross-list to additional platforms"
            ],
            "urgency": "medium"
        }
    ]
    
    return {
        "status": "mock",
        "source": "fallback",
        "stale_items": stale_items,
        "threshold_days": days_threshold,
        "total_stale": len(stale_items),
        "recommendations": {
            "immediate_action": f"{len(stale_items)} items need attention",
            "suggested_actions": [
                "Price adjustment",
                "Photo refresh", 
                "Platform expansion",
                "Bundle opportunities"
            ]
        }
    }


def _generate_fix_recommendations(items: List[Dict]) -> List[str]:
    """Generate recommendations to fix invalid items"""
    return [
        "Update missing product information",
        "Add required photos",
        "Fix pricing issues",
        "Complete marketplace-specific fields"
    ]


def _generate_duplicate_recommendations(duplicates: List[Dict]) -> List[str]:
    """Generate recommendations for handling duplicates"""
    if not duplicates:
        return []
    
    return [
        "Review pricing consistency across platforms",
        "Consolidate similar listings",
        "Update item variations (size, color)",
        "Consider removing lower-performing duplicates"
    ]


 