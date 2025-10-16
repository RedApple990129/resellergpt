"""
Multi-Agent System - Tools Package

This package contains all tool functions that agents can use to perform their tasks.
Tools are organized by functionality and can be shared across different agents.
"""

# ResellerGPT tools
from .vision import analyze_product_image, extract_text_from_image, detect_product_condition
from .listing import (
    create_listing_for_product,  # Main user-friendly function
    create_listing_from_uploaded_images,  # Backward compatibility
    create_listing_from_images_optimized,  # Legacy compatibility
)
from .listing_draft import (
    create_listing_draft,  # New 2-step workflow: Create draft
    publish_listing_from_draft,  # New 2-step workflow: Publish draft
    create_and_publish_listing,  # Workaround: Single-step for state issues
)
# Editing tools are now in crosslisting.py
from .stock_photos import generate_stock_photos, preview_stock_photos, replace_stock_photo
from .pricing import scrape_sold_listings, suggest_pricing_strategy, generate_pricing_rationale
from .crosslisting import (
    generate_crosslisting_content,
    optimize_for_platform,
    schedule_listings,
    edit_listing_draft,
    update_draft_field,
    show_current_draft,
    finish_editing,
    parse_and_update_draft,
    show_staged_updates,
    finish_editing_with_options,
    show_available_marketplace_areas,
    change_marketplace_area,
    show_current_marketplace_info,
    # New structured data editing tools
    validate_field_with_suggestions,
    get_field_suggestions,
    bulk_update_fields,
    get_editing_templates
)
from .handoff import create_handoff_tool

# Inventory tools  
from .inventory import (
    get_inventory_items, 
    get_active_listings,
    get_invalid_inventories,
    get_inventory_item_details,
    find_duplicate_items
)

__all__ = [
    # Vision tools
    "analyze_product_image",
    "extract_text_from_image", 
    "detect_product_condition",
    
    # Core listing tools
    "create_and_publish_listing",  # 🚀 WORKAROUND: Single-step for state issues
    "create_listing_draft",  # 🚀 NEW 2-STEP: Create draft
    "publish_listing_from_draft",  # 🚀 NEW 2-STEP: Publish draft
    "create_listing_for_product",  # Legacy single-step function
    "create_listing_from_uploaded_images",  # Backward compatibility
    "create_listing_from_images_optimized",  # Legacy compatibility
    
    # Listing editing tools
    "edit_listing_draft",  # Start editing mode (handoff to crosslisting_agent)
    "update_draft_field",  # Update specific draft fields (crosslisting_agent)
    "show_current_draft",  # Display draft details for editing (crosslisting_agent)
    "finish_editing",  # Complete editing (handoff back to listing_agent)
    "show_staged_updates",  # Show pending staged updates (crosslisting_agent)
    "finish_editing_with_options",  # Finish editing with publish/draft options
    "parse_and_update_draft",  # Parse natural language edits (crosslisting_agent)
    
    # Marketplace area editing tools
    "show_available_marketplace_areas",  # Show all connected marketplace areas
    "change_marketplace_area",  # Change marketplace area (us, ca, uk, etc.)
    "show_current_marketplace_info",  # Show current marketplace and area settings
    
    # Advanced structured data editing tools
    "validate_field_with_suggestions",  # Validate field values with smart suggestions
    "get_field_suggestions",  # Get intelligent field suggestions
    "bulk_update_fields",  # Perform bulk field updates with validation
    "get_editing_templates",  # Get editing templates for common scenarios
    
    # Stock photo tools
    "generate_stock_photos",
    "preview_stock_photos",
    "replace_stock_photo",
    
    # Pricing tools
    "scrape_sold_listings",
    "suggest_pricing_strategy",
    "generate_pricing_rationale",
    
    # Crosslisting tools
    "generate_crosslisting_content",
    "optimize_for_platform",
    "schedule_listings",
    
    # Inventory tools
    "get_inventory_items",
    "get_active_listings",
    "get_invalid_inventories",
    "get_inventory_item_details",
    "find_duplicate_items",
    
    # Handoff helper
    "create_handoff_tool",
] 