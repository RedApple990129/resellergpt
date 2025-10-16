"""
Crosslisting tools for ResellerGPT - Platform optimization, adaptation, and draft editing.
"""

import json
from typing import Dict, List, Optional, Annotated
from datetime import datetime
import asyncio
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from langchain_core.tools import InjectedToolCallId, tool
from langchain_core.messages import ToolMessage, AIMessage

# Global staging storage for draft updates
# Key: user_id or session_id, Value: staged draft updates
_draft_staging_storage = {}


def _get_staging_key(state: dict) -> str:
    """Generate a unique key for staging storage based on user/session info."""
    user_id = state.get("user_id", "unknown")
    listing_id = state.get("listing_id", "unknown") 
    thread_id = state.get("thread_id", "unknown")
    return f"user_{user_id}_listing_{listing_id}_thread_{thread_id}"


def _get_draft_field_mapping() -> dict:
    """Get the mapping from staged field names to actual draft_data field names."""
    return {
        "resale_price": "resale_price",
        "listing_price": "resale_price",
        "original_price": "original_price",
        "primary_color": "primary_color",
        "secondary_color": "secondary_color",
        "title": "title",
        "description": "description",
        "brand": "brand",
        "condition": "condition",
        "condition_text": "condition"
    }


def _get_field_display_labels() -> dict:
    """Get user-friendly display labels for field names."""
    return {
        "resale_price": "Listing Price",
        "original_price": "Original Price", 
        "primary_color": "Primary Color",
        "secondary_color": "Secondary Color",
        "title": "Title",
        "description": "Description",
        "brand": "Brand",
        "condition": "Condition"
    }


def _get_staged_updates(state: dict) -> dict:
    """Get current staged updates for this user/session."""
    key = _get_staging_key(state)
    return _draft_staging_storage.get(key, {})


def _update_staged_data(state: dict, field_updates: dict) -> None:
    """Update staged data with new field changes."""
    key = _get_staging_key(state)
    
    if key not in _draft_staging_storage:
        _draft_staging_storage[key] = {}
    
    _draft_staging_storage[key].update(field_updates)


def _clear_staged_data(state: dict) -> None:
    """Clear staged data after successful commit."""
    key = _get_staging_key(state)
    if key in _draft_staging_storage:
        del _draft_staging_storage[key]


def _validate_and_fix_draft_data(draft_data: dict) -> dict:
    """Ensure all colors and conditions in draft data are properly formatted."""
    updated_draft = draft_data.copy()
    
    # Check and fix primary_color
    if "primary_color" in updated_draft:
        current_color = updated_draft["primary_color"]
        if current_color:
            formatted_color = validate_and_format_poshmark_color(current_color)
            if formatted_color and formatted_color != current_color:
                updated_draft["primary_color"] = formatted_color
    
    # Check and fix secondary_color  
    if "secondary_color" in updated_draft:
        current_color = updated_draft["secondary_color"]
        if current_color:
            formatted_color = validate_and_format_poshmark_color(current_color)
            if formatted_color and formatted_color != current_color:
                updated_draft["secondary_color"] = formatted_color
    
    # Check and fix condition and condition_text
    if "condition" in updated_draft:
        current_condition = updated_draft["condition"]
        current_condition_text = updated_draft.get("condition_text", "")
        
        if isinstance(current_condition, str):
            numeric_value = map_condition_to_value(current_condition)
            if isinstance(numeric_value, int):
                updated_draft["condition"] = numeric_value
                formatted_label = map_condition_to_label(numeric_value)
                updated_draft["condition_text"] = formatted_label
        elif isinstance(current_condition, int):
            if not current_condition_text:
                expected_label = map_condition_to_label(current_condition)
                updated_draft["condition_text"] = expected_label
    
    return updated_draft


def _apply_staged_updates_to_draft(state: dict, draft_data: dict) -> dict:
    """Apply all staged updates to draft data and return the updated draft."""
    staged_updates = _get_staged_updates(state)
    
    if not staged_updates:
        return _validate_and_fix_draft_data(draft_data)
    
    updated_draft = draft_data.copy()
    draft_field_mapping = _get_draft_field_mapping()
    
    # Apply all staged updates with proper field mapping
    for field_name, new_value in staged_updates.items():
        actual_field_name = draft_field_mapping.get(field_name, field_name)
        
        # Handle special field processing
        if field_name == "condition" or field_name == "condition_text":
            if isinstance(new_value, str):
                numeric_value = map_condition_to_value(new_value)
                if isinstance(numeric_value, int):
                    new_value = numeric_value
        
        updated_draft[actual_field_name] = new_value
    
    return _validate_and_fix_draft_data(updated_draft)


def generate_crosslisting_content(listing_data: Dict, platforms: List[str]) -> Dict:
    """
    Generate optimized content for multiple platforms from a base listing.
    
    Args:
        listing_data (Dict): Base listing with title, description, price, etc.
        platforms (List[str]): Target platforms to optimize for
        
    Returns:
        Dict: Platform-specific content for each platform
    """
    try:
        platform_content = {}
        
        for platform in platforms:
            # Use the existing adapt_for_platform function
            adapted = adapt_for_platform(listing_data, platform)
            
            if adapted.get("status") == "success" or adapted.get("status") == "skeleton":
                platform_content[platform] = adapted["adapted_content"]
            else:
                # Fallback to basic adaptation
                platform_content[platform] = {
                    "title": listing_data.get("title", "")[:_get_title_limit(platform)],
                    "description": _adapt_description_style(listing_data.get("description", ""), platform),
                    "price": _adjust_price_for_platform(listing_data.get("price", 0), platform),
                    "tags": _generate_platform_tags_simple(listing_data, platform)
                }
        
        return {
            "status": "success",
            "platforms": platforms,
            "content": platform_content,
            "base_listing": listing_data,
            "optimizations_applied": [
                "Platform-specific titles",
                "Adapted descriptions", 
                "Optimized pricing",
                "Custom tags for each platform"
            ]
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "platforms": platforms
        }


def optimize_for_platform(listing_data: Dict, platform: str) -> Dict:
    """
    Deep optimization for a specific platform.
    
    Args:
        listing_data (Dict): Base listing data
        platform (str): Target platform
        
    Returns:
        Dict: Deeply optimized listing for the platform
    """
    try:
        # Get platform specifications
        platform_specs = _get_platform_specs(platform)
        
        # Optimize each component
        optimized_title = optimize_title_length(
            listing_data.get("title", ""), 
            platform, 
            listing_data.get("tags", [])
        )
        
        optimized_tags = generate_platform_tags(listing_data, platform)
        
        # Category mapping
        optimized_category = _map_category_for_platform(
            listing_data.get("category", ""), 
            platform
        )
        
        # Price optimization
        optimized_price = _adjust_price_for_platform(
            listing_data.get("price", 0), 
            platform
        )
        
        # Description optimization
        optimized_description = _optimize_description(listing_data, platform)
        
        return {
            "status": "success",
            "platform": platform,
            "optimized_listing": {
                "title": optimized_title["optimized_title"],
                "description": optimized_description,
                "price": optimized_price,
                "category": optimized_category,
                "tags": optimized_tags["tags"]
            },
            "optimization_details": {
                "title_optimization": optimized_title,
                "tag_optimization": optimized_tags,
                "platform_specs": platform_specs
            },
            "seo_score": _calculate_seo_score(listing_data, platform),
            "recommendations": _get_platform_recommendations(listing_data, platform)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "platform": platform
        }


def schedule_listings(listing_data: Dict, platforms: List[str], schedule_time: Optional[str] = None) -> Dict:
    """
    Schedule listings across multiple platforms.
    
    Args:
        listing_data (Dict): Base listing data
        platforms (List[str]): Target platforms
        schedule_time (str, optional): When to publish (ISO format)
        
    Returns:
        Dict: Scheduling results and status
    """
    try:
        # Generate content for all platforms
        crosslisting_content = generate_crosslisting_content(listing_data, platforms)
        
        if crosslisting_content["status"] != "success":
            return crosslisting_content
        
        scheduled_listings = {}
        publish_time = schedule_time or datetime.utcnow().isoformat()
        
        for platform in platforms:
            platform_content = crosslisting_content["content"][platform]
            
            # Create schedule entry
            scheduled_listings[platform] = {
                "content": platform_content,
                "scheduled_time": publish_time,
                "status": "scheduled",
                "platform_specific_settings": _get_platform_settings(platform),
                "estimated_publish_time": publish_time
            }
        
        return {
            "status": "success",
            "scheduled_platforms": platforms,
            "schedule_time": publish_time,
            "listings": scheduled_listings,
            "total_platforms": len(platforms),
            "next_steps": [
                "Review scheduled content",
                "Confirm publishing times",
                "Monitor listing performance"
            ]
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "platforms": platforms
        }


# Helper functions for the new main functions

def _get_platform_specs(platform: str) -> Dict:
    """Get detailed platform specifications"""
    specs = {
        "ebay": {
            "title_max": 80,
            "description_max": 4000,
            "tags_max": 20,
            "image_max": 12,
            "pricing_strategy": "competitive",
            "seo_focus": "keywords"
        },
        "poshmark": {
            "title_max": 50,
            "description_max": 500,
            "tags_max": 15,
            "image_max": 8,
            "pricing_strategy": "premium",
            "seo_focus": "brands"
        },
        "depop": {
            "title_max": 60,
            "description_max": 200,
            "tags_max": 30,
            "image_max": 4,
            "pricing_strategy": "trendy",
            "seo_focus": "hashtags"
        },
        "mercari": {
            "title_max": 60,
            "description_max": 1000,
            "tags_max": 10,
            "image_max": 12,
            "pricing_strategy": "value",
            "seo_focus": "condition"
        }
    }
    return specs.get(platform, specs["ebay"])


def _get_title_limit(platform: str) -> int:
    """Get title character limit for platform"""
    limits = {"ebay": 80, "poshmark": 50, "depop": 60, "mercari": 60}
    return limits.get(platform, 80)


def _adapt_description_style(description: str, platform: str) -> str:
    """Adapt description style for platform"""
    if platform == "poshmark":
        return f"💕 {description} \n\nBundle for discounts! Offers welcome! 🏠"
    elif platform == "depop":
        return f"{description} ✨\n\ndm for questions ♡"
    elif platform == "ebay":
        return f"{description}\n\nFast shipping with tracking!"
    else:  # mercari
        return f"{description}\n\nFast shipping!"


def _generate_platform_tags_simple(listing_data: Dict, platform: str) -> List[str]:
    """Simple tag generation for platforms"""
    base_tags = listing_data.get("tags", [])
    brand = listing_data.get("brand", "")
    
    if platform == "depop":
        return [f"#{tag}" for tag in base_tags[:5]] + ["#vintage", "#aesthetic"]
    elif platform == "poshmark":
        return base_tags + ["bundle", "offers welcome"] + ([brand.lower()] if brand else [])
    else:
        return base_tags[:10]


def _optimize_description(listing_data: Dict, platform: str) -> str:
    """Optimize description for specific platform"""
    base_desc = listing_data.get("description", "")
    platform_specs = _get_platform_specs(platform)
    max_length = platform_specs["description_max"]
    
    # Truncate if needed
    if len(base_desc) > max_length:
        base_desc = base_desc[:max_length-10] + "..."
    
    return _adapt_description_style(base_desc, platform)


def _calculate_seo_score(listing_data: Dict, platform: str) -> float:
    """Calculate SEO score for platform optimization"""
    score = 50.0  # Base score
    
    # Title optimization
    title = listing_data.get("title", "")
    if title and len(title) > 20:
        score += 15
    
    # Description
    description = listing_data.get("description", "")
    if description and len(description) > 50:
        score += 15
    
    # Tags
    tags = listing_data.get("tags", [])
    if len(tags) >= 5:
        score += 10
    
    # Brand
    if listing_data.get("brand"):
        score += 10
    
    return min(score, 100.0)


def _get_platform_recommendations(listing_data: Dict, platform: str) -> List[str]:
    """Get optimization recommendations for platform"""
    recommendations = []
    
    title = listing_data.get("title", "")
    if len(title) < 30:
        recommendations.append(f"Add more keywords to title (current: {len(title)} chars)")
    
    tags = listing_data.get("tags", [])
    if len(tags) < 5:
        recommendations.append("Add more tags for better discoverability")
    
    if not listing_data.get("brand"):
        recommendations.append("Include brand name for better search results")
    
    if platform == "poshmark" and not listing_data.get("size"):
        recommendations.append("Size is important for Poshmark - include if applicable")
    
    return recommendations


def _get_platform_settings(platform: str) -> Dict:
    """Get platform-specific publishing settings"""
    settings = {
        "ebay": {
            "listing_type": "auction_or_fixed",
            "duration": "7_days",
            "shipping": "calculated",
            "returns": "accepted"
        },
        "poshmark": {
            "listing_type": "fixed_price",
            "offers": "enabled",
            "bundle_discount": "15%",
            "share_frequency": "3x_daily"
        },
        "depop": {
            "listing_type": "fixed_price",
            "refresh": "daily",
            "hashtags": "required",
            "aesthetic": "important"
        },
        "mercari": {
            "listing_type": "fixed_price",
            "shipping": "seller_paid",
            "offers": "enabled",
            "promotion": "auto"
        }
    }
    return settings.get(platform, {})


# Keep existing functions for backward compatibility
@tool
def adapt_for_platform(listing_content: Dict, target_platform: str) -> Dict:
    """
    Adapt listing content for specific marketplace platform requirements.
    
    Args:
        listing_content (Dict): Original listing content
        target_platform (str): Target platform (ebay, poshmark, depop, mercari)
        
    Returns:
        Dict: Platform-adapted listing content
    """
    platform_adaptations = {
        "ebay": {
            "title_max_length": 80,
            "description_style": "detailed_professional",
            "keyword_focus": "searchability",
            "price_strategy": "competitive"
        },
        "poshmark": {
            "title_max_length": 50,
            "description_style": "social_branded", 
            "keyword_focus": "brand_names",
            "price_strategy": "premium_negotiable"
        },
        "depop": {
            "title_max_length": 100,
            "description_style": "casual_aesthetic",
            "keyword_focus": "trend_hashtags",
            "price_strategy": "youthful_competitive"
        },
        "mercari": {
            "title_max_length": 80,
            "description_style": "clear_practical",
            "keyword_focus": "condition_size",
            "price_strategy": "value_focused"
        }
    }
    
    # TODO: Implement actual content adaptation logic
    original_title = listing_content.get("title", "")
    original_description = listing_content.get("description", "")
    
    return {
        "status": "skeleton",
        "platform": target_platform,
        "adapted_content": {
            "title": f"{original_title[:platform_adaptations[target_platform]['title_max_length']]}",
            "description": f"Platform-optimized description for {target_platform}",
            "tags": generate_platform_tags(listing_content, target_platform)["tags"],
            "category": _map_category_for_platform(listing_content.get("category"), target_platform),
            "price": _adjust_price_for_platform(listing_content.get("price", 0), target_platform)
        },
        "adaptations_applied": [
            "Title length optimization",
            "Description tone adjustment", 
            "Platform-specific tags",
            "Category mapping",
            "Price strategy adjustment"
        ],
        "platform_specs": platform_adaptations[target_platform]
    }


@tool
def optimize_title_length(title: str, platform: str, keywords: List[str]) -> Dict:
    """
    Optimize title length and keyword placement for specific platform.
    
    Args:
        title (str): Original title
        platform (str): Target platform
        keywords (List[str]): Important keywords to include
        
    Returns:
        Dict: Optimized title variations
    """
    max_lengths = {
        "ebay": 80,
        "poshmark": 50, 
        "depop": 100,
        "mercari": 80
    }
    
    max_length = max_lengths.get(platform, 80)
    
    # TODO: Implement intelligent title optimization
    return {
        "status": "skeleton",
        "platform": platform,
        "original_title": title,
        "optimized_title": title[:max_length],
        "keyword_placement": {
            "primary_keywords": keywords[:3],
            "secondary_keywords": keywords[3:6],
            "placement_strategy": "front_loaded"
        },
        "character_count": len(title[:max_length]),
        "max_allowed": max_length,
        "seo_score": 8.5
    }


@tool
def generate_platform_tags(listing_content: Dict, platform: str) -> Dict:
    """
    Generate platform-specific tags and hashtags for optimal discoverability.
    
    Args:
        listing_content (Dict): Listing content with product details
        platform (str): Target platform
        
    Returns:
        Dict: Platform-optimized tags
    """
    base_tags = listing_content.get("tags", [])
    brand = listing_content.get("brand", "")
    category = listing_content.get("category", "")
    
    platform_tag_styles = {
        "ebay": {
            "style": "keywords",
            "max_tags": 20,
            "format": "space_separated"
        },
        "poshmark": {
            "style": "branded_descriptive", 
            "max_tags": 15,
            "format": "space_separated"
        },
        "depop": {
            "style": "aesthetic_hashtags",
            "max_tags": 30,
            "format": "hashtag"
        },
        "mercari": {
            "style": "practical_descriptive",
            "max_tags": 10,
            "format": "space_separated"
        }
    }
    
    # TODO: Implement sophisticated tag generation
    platform_specific_tags = {
        "ebay": base_tags + ["authentic", "fast-shipping", "return-accepted"],
        "poshmark": base_tags + ["trendy", "style", brand.lower()],
        "depop": ["#" + tag for tag in base_tags] + ["#vintage", "#aesthetic", "#y2k"],
        "mercari": base_tags + ["good-condition", "size-" + listing_content.get("size", "").lower()]
    }
    
    return {
        "status": "skeleton",
        "platform": platform,
        "tags": platform_specific_tags.get(platform, base_tags),
        "tag_style": platform_tag_styles[platform],
        "optimization_notes": [
            f"Optimized for {platform} discovery algorithm",
            "Included trending keywords",
            "Balanced brand and descriptive terms"
        ]
    }


def _map_category_for_platform(category: str, platform: str) -> str:
    """Helper function to map categories across platforms."""
    # TODO: Implement comprehensive category mapping
    category_mappings = {
        "ebay": {"Shoes": "Clothing, Shoes & Accessories > Men's Shoes"},
        "poshmark": {"Shoes": "Men > Shoes"},
        "depop": {"Shoes": "Shoes"},
        "mercari": {"Shoes": "Men > Shoes"}
    }
    
    return category_mappings.get(platform, {}).get(category, category)


def _adjust_price_for_platform(price: float, platform: str) -> float:
    """Helper function to adjust pricing strategy by platform."""
    # TODO: Implement platform-specific pricing logic
    price_adjustments = {
        "ebay": 1.0,      # Competitive pricing
        "poshmark": 1.15,  # Premium pricing for negotiation
        "depop": 0.95,     # Slightly lower for younger demographic  
        "mercari": 0.90    # Value-focused pricing
    }
    
    return round(price * price_adjustments.get(platform, 1.0), 2)


# =============================================================================
# DRAFT EDITING TOOLS - Interactive listing editing with state persistence
# =============================================================================

def format_category_display(category_data):
    """Format category JSON object into readable text"""
    if not category_data or not isinstance(category_data, dict):
        return "Not set"
    
    # Extract readable parts
    dept = category_data.get('departmentName', '')
    cat = category_data.get('categoryName', '')  
    subcat = category_data.get('subCategoryName', '')
    
    # Build readable string
    parts = [p for p in [dept, cat, subcat] if p]
    return ' > '.join(parts) if parts else "Not set"

def format_size_display(size_data):
    """Format size JSON object into readable text"""
    if not size_data or not isinstance(size_data, dict):
        return "N/A"
        
    # Extract readable parts
    size_obj = size_data.get('sizeObj', {})
    if isinstance(size_obj, dict):
        display = size_obj.get('display', '')
        display_with_system = size_obj.get('display_with_size_system', '')
        return display_with_system or display or "N/A"
    
    return "N/A"

def map_condition_to_value(condition_text):
    """Map user-friendly condition labels to numeric values"""
    condition_mapping = {
        # Condition 1: New With Tags / Box
        "new with tags": 1,
        "new with tags / box": 1,
        "new with box": 1,
        "new with tags/box": 1,
        "nwt": 1,
        
        # Condition 2: New Without Tags / Box  
        "new without tags": 2,
        "new without tags / box": 2,
        "new without box": 2,
        "new without tags/box": 2,
        "nwot": 2,
        
        # Condition 3: New With Defects
        "new with defects": 3,
        "new defects": 3,
        "defects": 3,
        
        # Condition 4: Pre-Owned
        "pre-owned": 4,
        "pre owned": 4,
        "preowned": 4,
        "used": 4,
        "good": 4,
        "excellent": 4,
        
        # Condition 5: Poor (Major flows)
        "poor": 5,
        "poor (major flows)": 5,
        "poor (major flaws)": 5,  # Accept both spellings for compatibility
        "major flows": 5,
        "major flaws": 5,  # Accept both spellings for compatibility
        "damaged": 5,
        "poor condition": 5
    }
    
    # Normalize input for matching
    normalized = condition_text.lower().strip()
    return condition_mapping.get(normalized, condition_text)

def map_condition_to_label(condition_value):
    """Map numeric condition values back to user-friendly labels"""
    condition_labels = {
        1: "New With Tags / Box",
        2: "New Without Tags / Box", 
        3: "New With Defects",
        4: "Pre-Owned",
        5: "Poor (Major flows)"  # ✅ Fixed: "flows" not "flaws"
    }
    
    # Handle both string and int inputs
    try:
        value = int(condition_value)
        return condition_labels.get(value, str(condition_value))
    except (ValueError, TypeError):
        return str(condition_value)

def validate_and_format_condition(condition_input):
    """Validate and format condition for consistency"""
    if not condition_input:
        return None
        
    # Try to map to numeric value first
    numeric_value = map_condition_to_value(condition_input)
    
    # If it's still text (invalid), return None
    if isinstance(numeric_value, str):
        return None
    
    # Return the proper formatted label
    return map_condition_to_label(numeric_value)


def validate_and_format_poshmark_color(color_input):
    """Validate and format color for Poshmark compatibility"""
    if not color_input or not isinstance(color_input, str):
        return None
    
    # Valid Poshmark colors (Navy is NOT supported by Poshmark)
    valid_colors = {
        "black": "Black",
        "blue": "Blue", 
        "brown": "Brown",
        "beige": "Beige",
        "cream": "Cream",
        "gold": "Gold",
        "gray": "Gray",
        "grey": "Gray",  # Alternative spelling
        "green": "Green",
        "orange": "Orange", 
        "pink": "Pink",
        "purple": "Purple",
        "red": "Red",
        "silver": "Silver",
        "yellow": "Yellow",
        "tan": "Tan",
        "white": "White"
    }
    
    # Normalize input for matching
    normalized = color_input.lower().strip()
    
    # Return properly formatted color if valid, None if invalid
    return valid_colors.get(normalized)

@tool
def edit_listing_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Initiate editing mode for the current draft by handing off to crosslisting_agent.
    This tool is called from listing_agent when user wants to edit the draft.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: A command to update the state and hand off to crosslisting agent
    """
    try:
        # Check if we have a draft to edit
        if not state.get("draft_created") or not state.get("draft_data"):
            tool_message = ToolMessage(
                content="No draft found to edit",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content="""❌ **No draft to edit!**
                
You need to create a draft first before editing. Say "create listing" to start.""",
                name="listing_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Handoff to crosslisting_agent for editing
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "handoff_to_crosslisting_agent", 
                "purpose": "edit_draft",
                "draft_data": state.get("draft_data", {})
            }),
            tool_call_id=tool_call_id,
        )
        
        # Create comprehensive handoff message with immediate draft preview
        draft_data = state.get("draft_data", {})
        title = draft_data.get("title", "Not set")
        description = draft_data.get("description", "Not set")
        listing_price = draft_data.get("listingPrice", draft_data.get("resale_price", "Not set"))
        original_price = draft_data.get("originPrice", draft_data.get("original_price", "Not set"))
        brand = draft_data.get("brand", "Not set")
        # Use map_condition_to_label to show user-friendly condition text
        condition_value = draft_data.get("condition", "Not set")
        condition = map_condition_to_label(condition_value) if condition_value != "Not set" else "Not set"
        primary_color = draft_data.get("primaryColor", draft_data.get("primary_color", "Not set"))
        secondary_color = draft_data.get("secondaryColor", draft_data.get("secondary_color", "Not set"))
        
        category = draft_data.get('category', {}).get('categoryName', 'N/A')
        size = draft_data.get('size', {}).get('sizeObj', {}).get('display', 'N/A')
        # STRUCTURED SUGGESTIONS (No regex needed!)
        structured_suggestions = [
            {"id": "edit_fields", "command": "edit details", "label": "Make changes to listing details", "variant": "secondary"},
            {"id": "show_full", "command": "show full details", "label": "Complete listing information", "variant": "secondary"},
            {"id": "done", "command": "done", "label": "Finish editing and choose publish/draft options", "variant": "primary"}
        ]
        
        # Create structured data for editing mode - handle price conversion safely
        def safe_float(value, default=0):
            try:
                return float(value) if value and str(value) != "Not set" else default
            except (ValueError, TypeError):
                return default

        structured_data = {
            "type": "listing_edit",
            "status": "info",
            "title": "Current Draft - Ready to Edit",
            "listing": {
                "title": title,
                "description": description,
                "listing_price": safe_float(listing_price),
                "original_price": safe_float(original_price),
                "category": category,
                "size": size,
                "brand": brand,
                "condition": condition,
                "primary_color": primary_color,
                "secondary_color": secondary_color,
                "platform": draft_data.get("platform", "Poshmark"),
                "area": draft_data.get("area", "US"),
                "images_count": draft_data.get('images_count', len(state.get("image_metadata", [])))
            }
        }

        ai_message = AIMessage(
            content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "edit_fields", "command": "edit details", "label": "Edit Details", "variant": "secondary"},
    {"id": "show_full", "command": "show full details", "label": "View All", "variant": "secondary"},
    {"id": "done", "command": "done", "label": "Done", "variant": "primary"}
])} -->""",
            name="crosslisting_agent"
        )
        
        # Update state to indicate we're in editing mode - no duplicate preview needed
        updates = {
            "messages": [tool_message, ai_message],
            "workflow_step": "editing",
            "active_agent": "crosslisting_agent",
            "handoff_complete": True  # Flag to prevent further listing_agent responses
        }
        
        return Command(
            update=updates,
            goto="crosslisting_agent"
        )
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error starting edit mode: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"❌ Sorry, I couldn't start the editor. Error: {str(e)}",
            name="listing_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})


@tool
def update_draft_field(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    field_name: str,
    new_value: str,
    user_message: str = ""
) -> Command:
    """
    Update a specific field in the draft data and state.
    Used by crosslisting_agent to apply user's edits.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        field_name: Name of the field to update
        new_value: New value for the field
        user_message: Optional user message context
        
    Returns:
        Command: A command to update the state with new draft data and messages
    """
    try:
        # Get current draft data
        draft_data = state.get("draft_data", {})
        if not draft_data:
            tool_message = ToolMessage(
                content="No draft data found to update",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content="❌ I can't find the draft to update. Please create a draft first.",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Field name mappings for update_draft_field  
        field_mappings = {
            "title": "title",
            "description": "description", 
            "listing_price": "resale_price",  # Use resale_price to match draft creation and display
            "resale_price": "resale_price",   # Allow both names for consistency
            "original_price": "original_price",  # Use original_price to match draft creation
            "brand": "brand",
            "condition": "condition",
            "primary_color": "primary_color",  # Use snake_case to match draft creation
            "secondary_color": "secondary_color",  # Use snake_case to match draft creation
            "tags": "tags"
        }
        
        if field_name not in field_mappings:
            tool_message = ToolMessage(
                content=f"Unknown field: {field_name}",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"❌ Sorry, I can't edit the field '{field_name}'. Available fields are: {', '.join(field_mappings.keys())}",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Store old value for display
        actual_field = field_mappings[field_name]
        old_value = draft_data.get(actual_field, "")
        
        # Special handling for condition field - convert label to numeric value
        if field_name == "condition":
            numeric_value = map_condition_to_value(new_value)
            
            draft_data[actual_field] = numeric_value
            # Also update condition_text field for consistency with initial draft
            draft_data["condition_text"] = map_condition_to_label(numeric_value)
            
            # For display purposes, show both the label and the stored value
            old_value_display = map_condition_to_label(old_value) if old_value else "Not set"
            new_value_display = f"{new_value} (stored as: {numeric_value})"
        elif field_name in ["primary_color", "secondary_color"]:
            # Special handling for color fields - validate and format for Poshmark
            formatted_color = validate_and_format_poshmark_color(new_value)
            
            if formatted_color is None:
                # Invalid color - provide interactive selection
                valid_colors = ["Black", "Blue", "Brown", "Beige", "Cream", "Gold", "Gray", "Green", "Orange", "Pink", "Purple", "Red", "Silver", "Yellow", "Tan", "White"]
                
                # Create a user-friendly color selection message
                color_options = []
                for i, color in enumerate(valid_colors, 1):
                    color_options.append(f"{i}. {color}")
                
                color_list = "\n".join(color_options)
                
                # Special message for Navy since it's commonly requested
                if new_value.lower().strip() == "navy":
                    selection_message = f"""❌ **Navy is not supported by Poshmark**

**Please choose from these valid colors:**

{color_list}

**How to select:**
- Say the color name: "Blue" or "Red"
- Or use a number: "option 2" for Blue
- Or try: "change color to Blue"

💡 **Tip:** Blue is the closest alternative to Navy!"""
                else:
                    selection_message = f"""❌ **"{new_value}" is not a valid Poshmark color**

**Please choose from these valid colors:**

{color_list}

**How to select:**
- Say the color name: "Blue" or "Red" 
- Or use a number: "option 2" for Blue
- Or try: "change color to Blue" """
                
                tool_message = ToolMessage(content=f"Invalid color: {new_value}", tool_call_id=tool_call_id)
                ai_message = AIMessage(content=selection_message, name="crosslisting_agent")
                return Command(update={"messages": [tool_message, ai_message]})
            
            draft_data[field_name] = formatted_color
            old_value_display = old_value if old_value else "Not set"
            new_value_display = formatted_color
        else:
            # Update the field with type conversion for numeric fields
            if field_name in ["listing_price", "resale_price", "original_price"]:
                # Convert price strings to float for proper formatting
                try:
                    draft_data[actual_field] = float(new_value)
                except ValueError:
                    draft_data[actual_field] = 0.0
            else:
                draft_data[actual_field] = new_value
            new_value_display = new_value
            old_value_display = old_value
        
        # Create response messages
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "field_updated",
                "field": field_name,
                "old_value": old_value_display,
                "new_value": new_value_display,
                "user_message": user_message
            }),
            tool_call_id=tool_call_id,
        )
        
        # Get updated draft details to show complete listing
        title = draft_data.get("title", "Not set")
        description = draft_data.get("description", "Not set")
        listing_price = draft_data.get("listingPrice", "Not set")
        original_price = draft_data.get("originPrice", "Not set")
        brand = draft_data.get("brand", "Not set")
        condition = map_condition_to_label(draft_data.get("condition", "Not set"))
        primary_color = draft_data.get("primaryColor", "Not set")
        secondary_color = draft_data.get("secondaryColor", "Not set")
        
        # Create structured data for field update - handle price conversion safely  
        def safe_float(value, default=0):
            try:
                return float(value) if value and str(value) != "Not set" else default
            except (ValueError, TypeError):
                return default

        structured_data = {
            "type": "field_update",
            "status": "success",
            "title": f"{field_name.replace('_', ' ').title()} Updated",
            "field_change": {
                "field_name": field_name.replace('_', ' ').title(),
                "old_value": old_value_display,
                "new_value": new_value_display
            },
            "listing": {
                "title": title,
                "description": description,
                "listing_price": safe_float(listing_price),
                "original_price": safe_float(original_price),
                "brand": brand,
                "condition": condition,
                "primary_color": primary_color,
                "secondary_color": secondary_color,
                "platform": draft_data.get("platform", "Poshmark"),
                "area": draft_data.get("area", "US"),
                "images_count": draft_data.get('images_count', len(state.get("image_metadata", [])))
            }
        }

        ai_message = AIMessage(
            content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "edit_more", "command": "edit details", "label": "Edit More", "variant": "secondary"},
    {"id": "show_full", "command": "show full details", "label": "View All", "variant": "secondary"},
    {"id": "done", "command": "done", "label": "Done", "variant": "primary"},
    {"id": "show_updates", "command": "show staged updates", "label": "View Changes", "variant": "secondary"}
])} -->""",
            name="crosslisting_agent"
        )
        
        # Update state with modified draft data
        updates = {
            "messages": [tool_message, ai_message],
            "draft_data": draft_data,
            "workflow_step": "editing"
        }
        
        return Command(update=updates)
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error updating field: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"❌ Sorry, I couldn't update the {field_name}. Error: {str(e)}",
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})


@tool
def show_staged_updates(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> str:
    """
    Show all currently staged updates that will be applied when published.
    Useful for reviewing changes before committing them.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        
    Returns:
        str: A summary of staged updates
    """
    try:
        staged_updates = _get_staged_updates(state)
        
        if not staged_updates:
            return "📝 No staged updates. All changes have been committed or no edits made yet."
        
        # Create structured data for staged updates display
        def safe_float(value, default=0):
            try:
                return float(value) if value and str(value) != "Not set" else default
            except (ValueError, TypeError):
                return default

        # Get current draft data with staged updates applied for display
        current_draft_with_updates = _apply_staged_updates_to_draft(state, state.get("draft_data", {}))
        
        # Format staged updates for bulk results structure
        successful_updates = []
        for field_name, new_value in staged_updates.items():
            # 🔧 FIX: Map field names to actual draft_data field names
            draft_field_mapping = _get_draft_field_mapping()
            actual_draft_field = draft_field_mapping.get(field_name, field_name)
            current_value = state.get("draft_data", {}).get(actual_draft_field, "Not set")
            
            # Format the display values properly
            if field_name == "condition":
                current_display = map_condition_to_label(current_value) if current_value != "Not set" else "Not set"
                new_display = map_condition_to_label(new_value) if isinstance(new_value, int) else new_value
            elif field_name in ["resale_price", "original_price"]:
                current_display = f"${current_value}" if current_value != "Not set" else "Not set"
                new_display = f"${new_value}"
            else:
                current_display = str(current_value)
                new_display = str(new_value)
                
            # Get proper display label for the field
            field_labels = _get_field_display_labels()
            display_label = field_labels.get(field_name, field_name.replace('_', ' ').title())
                
            successful_updates.append({
                "field": display_label,
                "old_value": current_display,
                "new_value": new_display
            })
        
        structured_data = {
            "type": "bulk_update",
            "status": "info",
            "title": f"Staged Updates ({len(staged_updates)} pending)",
            "bulk_results": {
                "successful_updates": successful_updates,
                "failed_updates": [],
                "warnings": ["These changes are staged and will be applied when you publish or save as draft"],
                "total_fields": len(staged_updates)
            },
            "listing": {
                "title": current_draft_with_updates.get("title", "Not set"),
                "brand": current_draft_with_updates.get("brand", "Not set"),
                "condition": map_condition_to_label(current_draft_with_updates.get("condition", "Not set")),
                "category": format_category_display(current_draft_with_updates.get("category")),
                "size": format_size_display(current_draft_with_updates.get("size")),
                "listing_price": safe_float(current_draft_with_updates.get("resale_price", 0)),
                "original_price": safe_float(current_draft_with_updates.get("original_price", 0)),
                "primary_color": current_draft_with_updates.get("primary_color", "Not set"),
                "secondary_color": current_draft_with_updates.get("secondary_color", "Not set"),
                "description": current_draft_with_updates.get("description", "No description"),
                "platform": current_draft_with_updates.get("platform", "Poshmark"),
                "area": current_draft_with_updates.get("area", "US"),
                "images_count": current_draft_with_updates.get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        # STRUCTURED SUGGESTIONS (No regex needed!)
        structured_suggestions = [
            {"id": "done", "command": "done", "label": "Options", "variant": "primary"},
            {"id": "publish", "command": "publish", "label": "Publish", "variant": "primary"},
            {"id": "save_draft", "command": "save as draft", "label": "Save Draft", "variant": "outline"}
        ]
        
        return f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(structured_suggestions)} -->"""
        
    except Exception as e:
        return f"❌ Error showing staged updates: {str(e)}"


@tool
def show_current_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Display the current draft data to the user.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: A command to update the state with draft display messages
    """
    draft_data = state.get("draft_data", {})
    
    if not draft_data:
        tool_message = ToolMessage(content="No draft data found", tool_call_id=tool_call_id)
        ai_message = AIMessage(content="❌ **No draft found!**\n\nYou need to create a draft first.", name="crosslisting_agent")
        return Command(update={"messages": [tool_message, ai_message]})
    
    tool_message = ToolMessage(content=json.dumps({"action": "show_draft", "draft_data": draft_data}), tool_call_id=tool_call_id)
    
    # Create structured data for current draft - handle price conversion safely
    def safe_float(value, default=0):
        try:
            return float(value) if value and str(value) != "Not set" else default
        except (ValueError, TypeError):
            return default

    structured_data = {
        "type": "listing",
        "status": "info",
        "title": "Current Draft",
        "listing": {
            "title": draft_data.get('title', 'Not set'),
            "brand": draft_data.get('brand', 'Not set'),
            "condition": map_condition_to_label(draft_data.get('condition', 'Not set')),
            "category": format_category_display(draft_data.get('category')),
            "size": format_size_display(draft_data.get('size')),
            "listing_price": safe_float(draft_data.get('resale_price', 0)),
            "original_price": safe_float(draft_data.get('original_price', 0)),
            "primary_color": draft_data.get('primary_color', 'Not set'),
            "secondary_color": draft_data.get('secondary_color', 'Not set'),
            "description": draft_data.get('description', 'No description'),
            "platform": draft_data.get('platform', 'Not set'),
            "area": draft_data.get('area', 'US'),
            "images_count": draft_data.get('images_count', len(state.get("image_metadata", [])))
        }
    }

    ai_message = AIMessage(
        content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "edit_fields", "command": "edit details", "label": "Edit Details", "variant": "secondary"},
    {"id": "show_full", "command": "show full details", "label": "View All", "variant": "secondary"},
    {"id": "done", "command": "done", "label": "Done", "variant": "primary"},
    {"id": "show_updates", "command": "show staged updates", "label": "View Changes", "variant": "secondary"}
])} -->""",
        name="crosslisting_agent"
    )
    
    return Command(update={"messages": [tool_message, ai_message]})



@tool
def finish_editing(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Finish editing by committing current draft_data to agent state and handoff to listing_agent.
    This ensures the listing_agent gets the most up-to-date draft data for publish decisions.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: A command to commit changes and hand off to listing agent
    """
    try:
        # 🎯 NEW STAGING APPROACH: Apply staged updates to draft_data before commit
        base_draft_data = state.get("draft_data", {})
        
        # Apply ALL staged updates to create the final draft_data
        current_draft_data = _apply_staged_updates_to_draft(state, base_draft_data)
        
        # Clear staging area after successful application
        _clear_staged_data(state)
        
        # Prepare summary of current draft for handoff
        draft_summary = {}
        if current_draft_data:
            draft_summary = {
                "title": current_draft_data.get("title", "Not set"),
                "resale_price": current_draft_data.get("resale_price", 0),
                "original_price": current_draft_data.get("original_price", 0),
                "brand": current_draft_data.get("brand", "Not set"),
                "condition": current_draft_data.get("condition_text", "Not set"),
                "primary_color": current_draft_data.get("primary_color", "Not set"),
                "secondary_color": current_draft_data.get("secondary_color", "Not set")
            }
        
        # Create only ToolMessage - the agent framework handles the rest
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "handoff_to_listing_agent",
                "purpose": "post_edit_decision",
                "editing_completed": True,
                "final_draft_summary": draft_summary
            }),
            tool_call_id=tool_call_id,
        )
        
        # 🎯 CRITICAL: Commit current draft_data to agent state before handoff
        # This ensures listing_agent gets the updated data for publish decisions
        # IMPORTANT: Preserve ALL original state fields needed for publishing
        # Get staged updates to check for area/pm_user_id changes
        staged_updates = _get_staged_updates(state)
        
        updates = {
            # Only add the ToolMessage - let the agent framework handle AI response
            "messages": state.get("messages", []) + [tool_message],
            "draft_data": current_draft_data,  # 🎯 COMMIT CURRENT DRAFT TO AGENT STATE
            "workflow_step": "review",  # Back to review stage for publish decision
            "active_agent": "listing_agent",
            # 🔑 PRESERVE CRITICAL PUBLISH FIELDS from original draft creation
            "listing_id": state.get("listing_id"),  # UUID for publish workflow
            "platform": state.get("platform"),  # Platform (Poshmark)
            # 🌍 UPDATE AREA AND PM_USER_ID FROM STAGED UPDATES IF CHANGED
            "area": staged_updates.get("area", state.get("area")),  # Use staged area if changed
            "pm_user_id": staged_updates.get("pm_user_id", state.get("pm_user_id")),  # Use staged pm_user_id if changed
            "post_id": state.get("post_id"),  # Poshmark post ID
            "xsrf_token": state.get("xsrf_token"),  # Poshmark XSRF token
            "image_metadata": state.get("image_metadata"),  # For image reconstruction
            "draft_created": state.get("draft_created", True),  # Draft creation flag
            "inventory_id": state.get("inventory_id"),  # Inventory ID if present
        }
        
        return Command(
            update=updates,
            goto="listing_agent",
            graph=Command.PARENT
        )
        
    except Exception as e:
        # Create only ToolMessage for error case - let framework handle AI response
        tool_message = ToolMessage(
            content=f"Error finishing edit: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        return Command(update={
            "messages": state.get("messages", []) + [tool_message]
        }) 


@tool
def finish_editing_with_options(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    action: str = "show_options"
) -> Command:
    """
    Finish editing and show user options: publish or save as draft.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        action: "show_options", "publish", or "draft"
        
    Returns:
        Command: A command to show options or proceed with chosen action
    """
    try:
        # Apply staged updates to create the final draft_data
        base_draft_data = state.get("draft_data", {})
        
        # Apply ALL staged updates to create the final draft_data
        current_draft_data = _apply_staged_updates_to_draft(state, base_draft_data)
        
        # Clear staging area after successful application
        _clear_staged_data(state)
        
        if action == "show_options":
            # Show user the options
            draft_summary = {
                "title": current_draft_data.get("title", "Not set"),
                "resale_price": current_draft_data.get("resale_price", 0),
                "brand": current_draft_data.get("brand", "Not set"),
                "condition_text": current_draft_data.get("condition_text", "Not set"),
            }
            
            tool_message = ToolMessage(
                content="Editing finished - showing options",
                tool_call_id=tool_call_id,
            )
            
            # Create structured data for final options - handle price conversion safely
            def safe_float(value, default=0):
                try:
                    return float(value) if value and str(value) != "Not set" else default
                except (ValueError, TypeError):
                    return default

            structured_data = {
                "type": "listing",
                "status": "success",
                "title": "Editing Complete!",
                "listing": {
                    "title": draft_summary['title'],
                    "listing_price": safe_float(draft_summary['resale_price']),
                    "brand": draft_summary['brand'],
                    "condition": draft_summary['condition_text'],
                    "description": current_draft_data.get('description', 'No description'),
                    "original_price": safe_float(current_draft_data.get('original_price', 0)),
                    "primary_color": current_draft_data.get('primary_color', 'Not set'),
                    "secondary_color": current_draft_data.get('secondary_color', 'Not set'),
                    "platform": current_draft_data.get('platform', 'Poshmark'),
                    "area": current_draft_data.get('area', 'US'),
                    "images_count": current_draft_data.get('images_count', len(state.get("image_metadata", [])))
                }
            }

            ai_message = AIMessage(
                content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "publish", "command": "publish", "label": "Publish Now", "variant": "primary"},
    {"id": "save_draft", "command": "save as draft", "label": "Save Draft", "variant": "outline"}
])} -->""",
            name="crosslisting_agent"
        )
        
            # Update state with the final draft data but don't change agents yet
            updates = {
                "messages": state.get("messages", []) + [tool_message, ai_message],
                "draft_data": current_draft_data,  # Commit the updated draft
                "workflow_step": "ready_for_action",  # New step for user decision
            }
        
            return Command(update=updates)
        
        elif action == "publish":
            # User chose to publish - handoff to listing agent
            tool_message = ToolMessage(
                content=json.dumps({
                    "action": "handoff_to_listing_agent",
                    "purpose": "publish_listing",
                    "editing_completed": True,
                }),
                tool_call_id=tool_call_id,
            )
        
            # Get staged updates for area/pm_user_id changes
            staged_updates = _get_staged_updates(state)
            
            # Preserve all critical state fields and handoff
            updates = {
                "messages": state.get("messages", []) + [tool_message],
                "draft_data": current_draft_data,
                "workflow_step": "review",
                "active_agent": "listing_agent",
                "listing_id": state.get("listing_id"),
                "platform": state.get("platform"),
                # 🌍 UPDATE AREA AND PM_USER_ID FROM STAGED UPDATES IF CHANGED
                "area": staged_updates.get("area", state.get("area")),
                "pm_user_id": staged_updates.get("pm_user_id", state.get("pm_user_id")),
                "post_id": state.get("post_id"),
                "xsrf_token": state.get("xsrf_token"),
                "image_metadata": state.get("image_metadata"),
                "draft_created": state.get("draft_created", True),
                "inventory_id": state.get("inventory_id"),
            }
            
            return Command(
                update=updates,
                goto="listing_agent",
                graph=Command.PARENT
            )
        
        elif action == "draft" or action == "save as draft":
            # User chose to save as draft - handoff to listing agent with draft action
            tool_message = ToolMessage(
                content=json.dumps({
                    "action": "handoff_to_listing_agent",
                    "purpose": "save_as_draft",
                    "editing_completed": True,
                }),
                tool_call_id=tool_call_id,
            )
        
            # Get staged updates for area/pm_user_id changes (same as publish)
            staged_updates = _get_staged_updates(state)
            
            # Preserve all critical state fields and handoff
            updates = {
                "messages": state.get("messages", []) + [tool_message],
                "draft_data": current_draft_data,
                "workflow_step": "review",
                "active_agent": "listing_agent",
                "listing_id": state.get("listing_id"),
                "platform": state.get("platform"),
                # 🌍 UPDATE AREA AND PM_USER_ID FROM STAGED UPDATES IF CHANGED
                "area": staged_updates.get("area", state.get("area")),
                "pm_user_id": staged_updates.get("pm_user_id", state.get("pm_user_id")),
                "post_id": state.get("post_id"),
                "xsrf_token": state.get("xsrf_token"),
                "image_metadata": state.get("image_metadata"),
                "draft_created": state.get("draft_created", True),
                "inventory_id": state.get("inventory_id"),
            }
            
            return Command(
                update=updates,
                goto="listing_agent",
                graph=Command.PARENT
            )
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error in finish_editing_with_options: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        return Command(update={
            "messages": state.get("messages", []) + [tool_message]
        })


@tool
def parse_and_update_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    user_message: str
) -> str:
    """
    Parse a natural-language edit command and apply the appropriate draft update.
    This tool can handle both single-field and multi-field updates by parsing them into JSON objects.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        user_message: The user's natural language edit request
        
    Returns:
        str: A success message with the applied updates (state updated directly)
        
    Examples:
        Single field: "change title to Night Art"
        Multi-field: "change title to Night Art and description to Wonderful Night Art and change listing price to 50"
    """
    try:
        from config.settings import get_llm
        
        text = (user_message or "").strip()
        if not text:
            return "❌ Empty edit command"
        
        # Check if we have draft data
        if not state.get("draft_data"):
            return "❌ No draft data to update"
        # Use AI to parse the user message into a JSON object
        llm = get_llm()
        
        # Create a prompt for parsing the user message
        parse_prompt = f"""
        You are an expert field extraction system. Parse the user's complete request (including ALL lines) and extract EVERY mentioned field into a JSON object.

        🚨 CRITICAL: The user request may span MULTIPLE LINES. You MUST read and process the ENTIRE request, not just the first line.

        AVAILABLE FIELDS:
        - title: string
        - description: string  
        - resale_price: number (for "listing price", "price", "resale price")
        - original_price: number (for "original price", "retail price")
        - brand: string
        - condition: string (EXACT values: "New With Tags / Box", "New Without Tags / Box", "New With Defects", "Pre-Owned", "Poor (Major flows)")
        - primary_color: string (first color)
        - secondary_color: string (second color)

        MAPPING RULES:
        - "listing price" OR "price" → resale_price (number)
        - "original price" → original_price (number)
        - "condition to pre owned" → condition: "Pre-Owned"
        - "color to X and Y" → primary_color: "X", secondary_color: "Y"
        - Remove $ symbols from prices

        COMPLETE USER REQUEST (MAY BE MULTI-LINE):
        ```
        {user_message}
        ```

        SCAN THE ENTIRE REQUEST ABOVE. Extract ALL fields mentioned across ALL lines.

        EXAMPLE: If the request contains "change listing price to 50 and original price to 55 and change brand to Nike, condition to pre owned" then you MUST extract: {{"resale_price": 50, "original_price": 55, "brand": "Nike", "condition": "Pre-Owned"}}

        RETURN ONLY VALID JSON WITH ALL FIELDS:
        """
        
        # Get the AI response
        response = llm.invoke(parse_prompt)
        response_text = response.content.strip()
        
        # Try to extract JSON from the response
        try:
            # Look for JSON in the response
            import re
            import json
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                updates = json.loads(json_str)
            else:
                # Try to parse the entire response as JSON
                updates = json.loads(response_text)
        except json.JSONDecodeError as e:
            return "❌ Failed to parse request"
        
        # Validate that we got a dictionary
        if not isinstance(updates, dict):
            return "❌ Invalid update format"
        
        # Validation: Check if LLM missed obvious fields and add fallback extraction
        user_lower = user_message.lower()
        expected_fields = []
        if "title" in user_lower: expected_fields.append("title")
        if "description" in user_lower: expected_fields.append("description")
        if any(word in user_lower for word in ["price", "listing price", "resale price"]): expected_fields.append("resale_price")
        if "original price" in user_lower: expected_fields.append("original_price")
        if "brand" in user_lower: expected_fields.append("brand")
        if "condition" in user_lower: expected_fields.append("condition")
        if "color" in user_lower: 
            expected_fields.append("primary_color")
            if "and" in user_lower and "color" in user_lower: expected_fields.append("secondary_color")
        
        missing_fields = [f for f in expected_fields if f not in updates]
        if missing_fields:
            
            # 🔧 FALLBACK EXTRACTION: Use regex patterns to extract missed fields
            import re
            
            for field in missing_fields:
                extracted_value = None
                
                if field == "resale_price":
                    # Look for "listing price to X", "price to X", etc.
                    price_patterns = [
                        r'listing price to (\d+(?:\.\d+)?)',
                        r'price to (\d+(?:\.\d+)?)',
                        r'resale price to (\d+(?:\.\d+)?)'
                    ]
                    for pattern in price_patterns:
                        match = re.search(pattern, user_lower)
                        if match:
                            extracted_value = float(match.group(1))
                            break
                            
                elif field == "original_price":
                    # Look for "original price to X"
                    match = re.search(r'original price to (\d+(?:\.\d+)?)', user_lower)
                    if match:
                        extracted_value = float(match.group(1))
                        
                elif field == "condition":
                    # Look for "condition to X" with flexible matching
                    condition_patterns = [
                        r'condition to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                        r'condition to ([^,]+?)(?=\s+and\s+change)',
                        r'condition to ([^,]+?)(?=\s+and\s+also)',
                    ]
                    
                    for pattern in condition_patterns:
                        match = re.search(pattern, user_lower)
                        if match:
                            condition_text = match.group(1).strip()
                            # Map common variations
                            if "pre owned" in condition_text or "preowned" in condition_text:
                                extracted_value = "Pre-Owned"
                            elif "new with tags" in condition_text:
                                extracted_value = "New With Tags / Box"
                            elif "new without tags" in condition_text:
                                extracted_value = "New Without Tags / Box"
                            elif "new with defects" in condition_text:
                                extracted_value = "New With Defects"
                            elif "poor" in condition_text:
                                extracted_value = "Poor (Major flows)"
                            else:
                                extracted_value = condition_text.title()
                            break
                            
                elif field == "brand":
                    # Look for "brand to X" with flexible matching
                    brand_patterns = [
                        r'brand to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                        r'brand to ([^,]+?)(?=\s+and\s+change)',
                        r'brand to ([^,]+?)(?=\s+condition)',
                        r'brand to ([^,]+?)(?=\s+and\s+also)',
                    ]
                    
                    for pattern in brand_patterns:
                        match = re.search(pattern, user_lower)
                        if match:
                            extracted_value = match.group(1).strip().title()
                            break
                        
                elif field == "title":
                    # Look for "title to X"
                    match = re.search(r'title to ([^,]+?)(?:\s+and\s+|$)', user_lower)
                    if match:
                        extracted_value = match.group(1).strip()
                        
                elif field == "description":
                    # Look for "description to X"
                    match = re.search(r'description to ([^,]+?)(?:\s+and\s+|$)', user_lower)
                    if match:
                        extracted_value = match.group(1).strip()
                        
                elif field == "primary_color":
                    # Look for "color to X and Y" or "color to X"
                    color_patterns = [
                        r'color to ([^,]+?)(?:\s*,|\s+and\s+change|\s*$)',
                        r'color to ([^,]+?)(?=\s+and\s+also)',
                        r'change color to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                        r'also change color to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                    ]
                    
                    for pattern in color_patterns:
                        color_match = re.search(pattern, user_lower)
                        if color_match:
                            colors = color_match.group(1).strip()
                            if " and " in colors:
                                color_parts = colors.split(" and ")
                                extracted_value = color_parts[0].strip()
                            else:
                                extracted_value = colors
                            break
                            
                elif field == "secondary_color":
                    # Look for "color to X and Y"
                    color_patterns = [
                        r'color to ([^,]+?)(?:\s*,|\s+and\s+change|\s*$)',
                        r'color to ([^,]+?)(?=\s+and\s+also)',
                        r'change color to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                        r'also change color to ([^,]+?)(?:\s*,|\s+and\s+|\s*$)',
                    ]
                    
                    for pattern in color_patterns:
                        color_match = re.search(pattern, user_lower)
                        if color_match:
                            colors = color_match.group(1).strip()
                            if " and " in colors:
                                color_parts = colors.split(" and ")
                                if len(color_parts) > 1:
                                    extracted_value = color_parts[1].strip()
                            break
                
                if extracted_value is not None:
                    updates[field] = extracted_value
        
        # Apply the updates to the draft data
        draft_data = state["draft_data"].copy()
        applied_updates = []
        
        for field_name, new_value in updates.items():
            old_value = draft_data.get(field_name, "Not set")
        
            # Handle different field types
            if field_name in ["resale_price", "original_price"]:
                # Convert price strings to float
                try:
                    draft_data[field_name] = float(new_value)
                    applied_updates.append(f"✅ {field_name}: ${old_value} → ${new_value}")
                except ValueError:
                    applied_updates.append(f"❌ {field_name}: Invalid price value '{new_value}'")
                continue
            elif field_name == "condition":
                # Handle condition field with numeric mapping
                numeric_value = map_condition_to_value(new_value)
                
                # Validate that we got a numeric value (not still a string)
                if isinstance(numeric_value, int):
                    draft_data[field_name] = numeric_value
                    formatted_label = map_condition_to_label(numeric_value)
                    draft_data["condition_text"] = formatted_label
                    old_display = map_condition_to_label(old_value) if old_value else "Not set"
                    applied_updates.append(f"✅ {field_name}: {old_display} → {formatted_label}")
                else:
                    applied_updates.append(f"❌ {field_name}: Invalid condition '{new_value}'")
                    continue
            elif field_name in ["primary_color", "secondary_color"]:
                # Validate and format colors
                formatted_color = validate_and_format_poshmark_color(new_value)
                if formatted_color:
                    draft_data[field_name] = formatted_color
                    applied_updates.append(f"✅ {field_name}: {old_value} → {formatted_color}")
                else:
                    applied_updates.append(f"❌ {field_name}: Invalid color '{new_value}'")
                    continue
            elif field_name == "area":
                # Handle marketplace area changes
                new_area = new_value.lower().strip()
                valid_areas = ["us", "ca", "uk", "gb"]
                
                if new_area not in valid_areas:
                    applied_updates.append(f"❌ {field_name}: Invalid area '{new_value}' (valid: {', '.join(valid_areas)})")
                    continue
                
                # Validate account availability for the new area
                from auth.auth_service import get_user_session_context
                from tools.listing_draft import resolve_pm_user_id
                import asyncio
                
                try:
                    user_session = get_user_session_context()
                    if user_session:
                        current_platform = state.get("platform", "Poshmark")
                        if current_platform.lower() == "poshmark":
                            new_pm_user_id = asyncio.run(resolve_pm_user_id(user_session, new_area))
                            if not new_pm_user_id:
                                applied_updates.append(f"❌ {field_name}: No {current_platform} account found for area '{new_area.upper()}'")
                                continue
                            
                            # Store the new pm_user_id along with the area
                            draft_data[field_name] = new_area
                            # We'll stage the pm_user_id update separately
                            applied_updates.append(f"✅ {field_name}: {old_value.upper() if old_value else 'Not set'} → {new_area.upper()}")
                        else:
                            # For non-Poshmark platforms, just update the area
                            draft_data[field_name] = new_area
                            applied_updates.append(f"✅ {field_name}: {old_value.upper() if old_value else 'Not set'} → {new_area.upper()}")
                    else:
                        applied_updates.append(f"❌ {field_name}: Cannot validate account for area '{new_area}' - user session not found")
                        continue
                except Exception as e:
                    applied_updates.append(f"❌ {field_name}: Error validating area '{new_area}': {str(e)}")
                    continue
            else:
                # Handle string fields
                draft_data[field_name] = new_value
                applied_updates.append(f"✅ {field_name}: {old_value} → {new_value}")
        
        # Check if we have valid updates
        if not applied_updates:
            return "❌ No valid updates found"
        
        # 🎯 NEW APPROACH: Store updates in STAGING area instead of direct state modification
        # Only update staging - finish_editing() will commit to state via Command
        
        # Prepare the staged updates (only changed fields)
        staged_updates = {}

        for field_name, new_value in updates.items():
            old_value = state["draft_data"].get(field_name)
            
            # For color fields, ensure we use the validated formatted value
            if field_name in ["primary_color", "secondary_color"]:
                # Find the formatted value from applied_updates
                for update_msg in applied_updates:
                    if field_name in update_msg and "✅" in update_msg:
                        # Extract the formatted value from "old → new" format
                        parts = update_msg.split(" → ")
                        if len(parts) == 2:
                            formatted_value = parts[1]
                            staged_updates[field_name] = formatted_value
                            break
                else:
                    # Fallback: validate the new_value again
                    formatted_color = validate_and_format_poshmark_color(new_value)
                    if formatted_color:
                        staged_updates[field_name] = formatted_color
            elif field_name == "area":
                # For area changes, also stage the pm_user_id update
                new_area = new_value.lower().strip()
                old_area = state.get("area", "us")
                
                if old_area != new_area:
                    staged_updates[field_name] = new_area
                    
                    # Also resolve and stage the new pm_user_id for Poshmark
                    current_platform = state.get("platform", "Poshmark")
                    if current_platform.lower() == "poshmark":
                        from auth.auth_service import get_user_session_context
                        from tools.listing_draft import resolve_pm_user_id
                        import asyncio
                        
                        try:
                            user_session = get_user_session_context()
                            if user_session:
                                new_pm_user_id = asyncio.run(resolve_pm_user_id(user_session, new_area))
                                if new_pm_user_id:
                                    staged_updates["pm_user_id"] = new_pm_user_id
                        except Exception as e:
                            pass  # Log error if needed
            elif old_value != new_value:  # Only stage actual changes for non-color fields
                staged_updates[field_name] = new_value
        
        # Store updates in staging (NOT in state)
        _update_staged_data(state, staged_updates)
        
        # Create structured data for field updates display
        def safe_float(value, default=0):
            try:
                return float(value) if value and str(value) != "Not set" else default
            except (ValueError, TypeError):
                return default

        # Get current draft data with staged updates applied for display
        current_draft_with_updates = _apply_staged_updates_to_draft(state, state.get("draft_data", {}))
        

        
        # Get ALL staged updates (not just current batch) for accurate display
        all_staged_updates = _get_staged_updates(state)
        
        # Create successful_updates from ALL staged updates (not just current batch)
        successful_updates = []
        
        for field_name, new_value in all_staged_updates.items():
            
            # Map field names to actual draft_data field names
            draft_field_mapping = _get_draft_field_mapping()
            
            # Get the actual field name used in draft_data
            actual_draft_field = draft_field_mapping.get(field_name, field_name)
            current_value = state.get("draft_data", {}).get(actual_draft_field, "Not set")
            
            # Format the display values properly
            if field_name == "condition":
                current_display = map_condition_to_label(current_value) if current_value != "Not set" else "Not set"
                new_display = map_condition_to_label(new_value) if isinstance(new_value, int) else new_value
            elif field_name in ["resale_price", "original_price"]:
                current_display = f"${current_value}" if current_value != "Not set" else "Not set"
                new_display = f"${new_value}"
            else:
                current_display = str(current_value)
                new_display = str(new_value)
                
            # Get proper display label for the field
            field_labels = _get_field_display_labels()
            display_label = field_labels.get(field_name, field_name.replace('_', ' ').title())
                
            update_entry = {
                "field": display_label,
                "old_value": current_display,
                "new_value": new_display
            }
            successful_updates.append(update_entry)

        structured_data = {
            "type": "bulk_update",
            "status": "success",
            "title": f"Updated {len(successful_updates)} Fields",
            "bulk_results": {
                "successful_updates": successful_updates,
                "failed_updates": [],
                "warnings": [],
                "total_fields": len(successful_updates)
            },
            "listing": {
                "title": current_draft_with_updates.get("title", "Not set"),
                "brand": current_draft_with_updates.get("brand", "Not set"),
                "condition": map_condition_to_label(current_draft_with_updates.get("condition", "Not set")),
                "category": format_category_display(current_draft_with_updates.get("category")),
                "size": format_size_display(current_draft_with_updates.get("size")),
                "listing_price": safe_float(current_draft_with_updates.get("resale_price", 0)),
                "original_price": safe_float(current_draft_with_updates.get("original_price", 0)),
                "primary_color": current_draft_with_updates.get("primary_color", "Not set"),
                "secondary_color": current_draft_with_updates.get("secondary_color", "Not set"),
                "description": current_draft_with_updates.get("description", "No description"),
                "platform": current_draft_with_updates.get("platform", "Poshmark"),
                "area": current_draft_with_updates.get("area", "US"),
                "images_count": current_draft_with_updates.get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        # STRUCTURED SUGGESTIONS (No regex needed!)
        structured_suggestions = [
            {"id": "done", "command": "done", "label": "Options", "variant": "primary"},
            {"id": "publish", "command": "publish", "label": "Publish", "variant": "primary"},
            {"id": "save_draft", "command": "save as draft", "label": "Save Draft", "variant": "outline"},
            {"id": "show_updates", "command": "show staged updates", "label": "View Changes", "variant": "secondary"}
        ]
        
        # Clean response with structured data
        structured_response = f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(structured_suggestions)} -->"""
        
        return structured_response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        tool_message = ToolMessage(
            content=f"Error processing update: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content="""❌ An error occurred while processing your request.

Please try again with a simpler format:
- "change title to Night Art"
- "set price to 30"
- "brand should be Nike" """,
            name="crosslisting_agent"
        )
        
        return f"❌ Error: {str(e)}"


@tool
def show_available_marketplace_areas(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Show available marketplace areas for the current user and their connected accounts.
    Displays area-specific user IDs and connection status.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: A command to display available marketplace areas and accounts
    """
    try:
        from auth.auth_service import get_user_session_context
        
        user_session = get_user_session_context()
        if not user_session:
            tool_message = ToolMessage(
                content="User session not found",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content="❌ I can't access your account information. Please make sure you're logged in.",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Get current platform and area from state
        current_platform = state.get("platform", "Poshmark").lower()
        current_area = state.get("area", "us")
        
        # Build marketplace areas display
        areas_info = []
        
        # Check marketplace_connections (current system)
        if hasattr(user_session.user, 'marketplace_connections'):
            marketplace_connections = user_session.user.marketplace_connections or []
            
            for connection in marketplace_connections:
                if (hasattr(connection, 'marketplace') and 
                    connection.marketplace.lower() == current_platform and
                    hasattr(connection, 'area') and connection.area):
                    
                    status = "✅ Connected" if (hasattr(connection, 'is_connected') and connection.is_connected) else "❌ Disconnected"
                    is_current = "🎯 CURRENT" if connection.area == current_area else ""
                    
                    areas_info.append({
                        "area": connection.area.upper(),
                        "marketplace_user_id": getattr(connection, 'marketplace_user_id', 'Not set'),
                        "username": getattr(connection, 'username', 'Not set'),
                        "email": getattr(connection, 'email', 'Not set'),
                        "status": status,
                        "is_current": is_current
                    })
        
        # Check PSK accounts (legacy system) for Poshmark
        if current_platform == "poshmark" and hasattr(user_session.user, 'psk_accounts'):
            psk_accounts = user_session.user.psk_accounts or []
            existing_areas = {info["area"].lower() for info in areas_info}
            
            for account in psk_accounts:
                if (hasattr(account, 'area') and 
                    account.area and 
                    account.area not in existing_areas):
                    
                    is_current = "🎯 CURRENT" if account.area == current_area else ""
                    
                    areas_info.append({
                        "area": account.area.upper(),
                        "marketplace_user_id": getattr(account, 'pm_user_id', 'Not set'),
                        "username": getattr(account, 'pm_username', 'Not set'),
                        "email": getattr(account, 'pm_email', 'Not set'),
                        "status": "✅ Connected (PSK)",
                        "is_current": is_current
                    })
        
        if not areas_info:
            tool_message = ToolMessage(
                content="No marketplace areas found",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **No {current_platform.title()} accounts found!**
                
You need to connect your {current_platform.title()} accounts first before you can switch areas.
Please link your accounts in the settings.""",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Sort areas for consistent display
        areas_info.sort(key=lambda x: x["area"])
        
        # Create structured data for areas
        structured_data = {
            "type": "available_areas",
            "status": "info",
            "title": f"Available {current_platform.title()} Areas",
            "areas": {
                "platform": current_platform.title(),
                "current_area": current_area.upper(),
                "accounts": areas_info
            }
        }
        
        # Create simple display message
        areas_display = f"""🌍 **Available {current_platform.title()} Areas**

**Current Selection:** {current_area.upper()} 🎯

<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->"""
        
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "show_marketplace_areas",
                "current_platform": current_platform,
                "current_area": current_area,
                "available_areas": areas_info
            }),
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=areas_display,
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error showing marketplace areas: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"❌ Sorry, I encountered an error while showing marketplace areas: {str(e)}",
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})


@tool
def change_marketplace_area(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    new_area: str
) -> Command:
    """
    Change the marketplace area for the current listing.
    This affects which marketplace account will be used for publishing.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        new_area: New area to switch to (us, ca, uk, etc.)
        
    Returns:
        Command: A command to update the area and resolve new user account
    """
    try:
        from auth.auth_service import get_user_session_context
        from tools.listing_draft import resolve_pm_user_id
        
        # Normalize area input
        new_area = new_area.lower().strip()
        
        # Validate area format
        valid_areas = ["us", "ca", "uk", "gb"]
        if new_area not in valid_areas:
            tool_message = ToolMessage(
                content=f"Invalid area: {new_area}",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **Invalid area: {new_area.upper()}**

Valid areas are: **{', '.join([area.upper() for area in valid_areas])}**

Please try again with a valid area. For example:
• "change area to US"  
• "change area to CA"
• "change area to UK" """,
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Get current state info
        current_area = state.get("area", "us")
        current_platform = state.get("platform", "Poshmark")
        
        if new_area == current_area:
            tool_message = ToolMessage(
                content=f"Area already set to {new_area}",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""ℹ️ **Already using {new_area.upper()}**

You're already set to {new_area.upper()} area. No changes needed!

Current settings:
• **Platform**: {current_platform}
• **Area**: {new_area.upper()} 🎯""",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Get user session to validate account availability
        user_session = get_user_session_context()
        if not user_session:
            tool_message = ToolMessage(
                content="User session not found",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content="❌ I can't access your account information. Please make sure you're logged in.",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # For Poshmark, resolve the pm_user_id for the new area
        new_pm_user_id = None
        if current_platform.lower() == "poshmark":
            # Use asyncio to run the async function
            import asyncio
            try:
                new_pm_user_id = asyncio.run(resolve_pm_user_id(user_session, new_area))
            except Exception as e:
                pass  # Handle silently or use proper logging if needed
        
        # Check if account exists for new area
        if current_platform.lower() == "poshmark" and not new_pm_user_id:
            tool_message = ToolMessage(
                content=f"No account found for area {new_area}",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **No {current_platform} account found for {new_area.upper()}**

You don't have a connected {current_platform} account for the {new_area.upper()} area.

**To fix this:**
1. Go to your account settings
2. Connect your {current_platform} {new_area.upper()} account  
3. Come back and try changing the area again

**Available Commands:**
• `show available areas` - See all connected accounts
• `change area to [AREA]` - Switch to a different connected area""",
                name="crosslisting_agent"
            )
            
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Get account info for display
        account_info = {"username": "Not available", "email": "Not available"}
        
        # Try to get account details from marketplace_connections
        if hasattr(user_session.user, 'marketplace_connections'):
            marketplace_connections = user_session.user.marketplace_connections or []
            for connection in marketplace_connections:
                if (hasattr(connection, 'marketplace') and 
                    connection.marketplace.lower() == current_platform.lower() and 
                    hasattr(connection, 'area') and connection.area == new_area):
                    account_info["username"] = getattr(connection, 'username', 'Not available')
                    account_info["email"] = getattr(connection, 'email', 'Not available')
                    break
        
        # Fallback to PSK accounts for Poshmark
        if (account_info["username"] == "Not available" and 
            current_platform.lower() == "poshmark" and 
            hasattr(user_session.user, 'psk_accounts')):
            psk_accounts = user_session.user.psk_accounts or []
            for account in psk_accounts:
                if hasattr(account, 'area') and account.area == new_area:
                    account_info["username"] = getattr(account, 'pm_username', 'Not available')
                    account_info["email"] = getattr(account, 'pm_email', 'Not available')
                    break
        
        # Stage the area change (don't commit to state yet)
        area_updates = {
            "area": new_area,
            "pm_user_id": new_pm_user_id  # Update pm_user_id for the new area
        }
        
        _update_staged_data(state, area_updates)
        
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "area_changed",
                "old_area": current_area,
                "new_area": new_area,
                "platform": current_platform,
                "pm_user_id": new_pm_user_id,
                "account_info": account_info
            }),
            tool_call_id=tool_call_id,
        )
        
        # Create structured data for area change
        structured_data = {
            "type": "area_change",
            "status": "success", 
            "title": f"Area Changed to {new_area.upper()}!",
            "area_change": {
                "from_area": current_area.upper(),
                "to_area": new_area.upper(),
                "platform": current_platform,
                "account_username": account_info['username'],
                "account_email": account_info['email'],
                "user_id": new_pm_user_id or 'Not available'
            }
        }

        ai_message = AIMessage(
            content=f"""✅ **Area changed successfully!** This change is staged and will take effect when you publish or save the draft.

<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->""",
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error changing marketplace area: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"❌ Sorry, I encountered an error while changing the marketplace area: {str(e)}",
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})


@tool  
def show_current_marketplace_info(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Show current marketplace and area information for the listing.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: A command to display current marketplace information
    """
    try:
        # Get current settings from state and staged updates
        base_platform = state.get("platform", "Poshmark")
        base_area = state.get("area", "us")
        base_pm_user_id = state.get("pm_user_id")
        
        # Apply any staged updates to get current values
        staged_updates = _get_staged_updates(state)
        current_platform = staged_updates.get("platform", base_platform)
        current_area = staged_updates.get("area", base_area)
        current_pm_user_id = staged_updates.get("pm_user_id", base_pm_user_id)
        
        # Check if there are pending area changes
        area_changed = "area" in staged_updates
        platform_changed = "platform" in staged_updates
        has_pending_changes = area_changed or platform_changed
        
        # Get account info
        from auth.auth_service import get_user_session_context
        
        user_session = get_user_session_context()
        account_info = {"username": "Not available", "email": "Not available"}
        
        if user_session:
            # Try marketplace_connections first
            if hasattr(user_session.user, 'marketplace_connections'):
                marketplace_connections = user_session.user.marketplace_connections or []
                for connection in marketplace_connections:
                    if (hasattr(connection, 'marketplace') and 
                        connection.marketplace.lower() == current_platform.lower() and 
                        hasattr(connection, 'area') and connection.area == current_area):
                        account_info["username"] = getattr(connection, 'username', 'Not available')
                        account_info["email"] = getattr(connection, 'email', 'Not available')
                        break
            
            # Fallback to PSK accounts for Poshmark
            if (account_info["username"] == "Not available" and 
                current_platform.lower() == "poshmark" and 
                hasattr(user_session.user, 'psk_accounts')):
                psk_accounts = user_session.user.psk_accounts or []
                for account in psk_accounts:
                    if hasattr(account, 'area') and account.area == current_area:
                        account_info["username"] = getattr(account, 'pm_username', 'Not available')
                        account_info["email"] = getattr(account, 'pm_email', 'Not available')
                        break
        
        # Build display message
        status_icon = "⚠️" if has_pending_changes else "✅"
        changes_text = " (PENDING CHANGES)" if has_pending_changes else ""
        
        marketplace_display = f"""🎯 **Current Marketplace Settings{changes_text}**

**Platform**: {current_platform} {status_icon}
**Area**: {current_area.upper()} {status_icon}
**Account**: {account_info['username']} ({account_info['email']})
**User ID**: `{current_pm_user_id or 'Not available'}`"""

        if has_pending_changes:
            marketplace_display += f"""

**⚠️ Pending Changes:**"""
            
            if area_changed:
                marketplace_display += f"""
• Area: {base_area.upper()} → {current_area.upper()}"""
            
            if platform_changed:
                marketplace_display += f"""
• Platform: {base_platform} → {current_platform}"""
            
            marketplace_display += f"""

**To apply changes:**
• Say **"publish"** to publish with new settings
• Say **"save as draft"** to save with new settings"""

        marketplace_display += f"""

**Available Commands:**
• `change area to [AREA]` - Switch marketplace area
• `show available areas` - See all connected accounts
• `show current area` - Display this information again"""
        
        tool_message = ToolMessage(
            content=json.dumps({
                "action": "show_current_marketplace_info",
                "current_platform": current_platform,
                "current_area": current_area,
                "pm_user_id": current_pm_user_id,
                "account_info": account_info,
                "has_pending_changes": has_pending_changes,
                "staged_updates": staged_updates
            }),
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=marketplace_display,
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"Error showing marketplace info: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"❌ Sorry, I encountered an error while showing marketplace information: {str(e)}",
            name="crosslisting_agent"
        )
        
        return Command(update={"messages": [tool_message, ai_message]})


@tool
def validate_field_with_suggestions(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    field_name: str,
    field_value: str
) -> str:
    """
    Validate a field value and provide structured suggestions for improvement.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        field_name: The field to validate
        field_value: The proposed value
        
    Returns:
        str: Structured validation result with suggestions
    """
    try:
        validation_result = {
            "field_name": field_name,
            "field_value": field_value,
            "is_valid": True,
            "formatted_value": field_value,
            "suggestions": [],
            "warnings": [],
            "errors": []
        }
        
        # Field-specific validation
        if field_name == "title":
            # Title validation
            if len(field_value) < 10:
                validation_result["warnings"].append("Title is quite short - consider adding more descriptive keywords")
                validation_result["suggestions"].append("Add brand, color, or style details")
            elif len(field_value) > 50:
                validation_result["warnings"].append("Title may be too long for some platforms")
                validation_result["suggestions"].append("Consider shortening to 50 characters or less")
            
            # Check for common improvements
            if not any(word.lower() in field_value.lower() for word in ["new", "vintage", "rare", "authentic"]):
                validation_result["suggestions"].append("Consider adding condition keywords like 'New', 'Vintage', or 'Authentic'")
                
        elif field_name in ["resale_price", "original_price"]:
            # Price validation
            try:
                price = float(field_value)
                validation_result["formatted_value"] = price
                
                if price <= 0:
                    validation_result["is_valid"] = False
                    validation_result["errors"].append("Price must be greater than 0")
                elif price < 5:
                    validation_result["warnings"].append("Very low price - consider if this is correct")
                elif price > 1000:
                    validation_result["warnings"].append("High price - ensure this is accurate")
                    
                # Pricing suggestions
                if field_name == "resale_price":
                    original_price = state.get("draft_data", {}).get("original_price", 0)
                    if original_price and price > original_price:
                        validation_result["warnings"].append("Resale price is higher than original price")
                        
            except ValueError:
                validation_result["is_valid"] = False
                validation_result["errors"].append("Price must be a valid number")
                
        elif field_name == "condition":
            # Condition validation
            valid_conditions = ["New With Tags / Box", "New Without Tags / Box", "New With Defects", "Pre-Owned", "Poor (Major flows)"]
            if field_value not in valid_conditions:
                # Try to map common variations
                condition_mapping = {
                    "new": "New With Tags / Box",
                    "nwt": "New With Tags / Box",
                    "new with tags": "New With Tags / Box",
                    "new without tags": "New Without Tags / Box",
                    "nwot": "New Without Tags / Box",
                    "used": "Pre-Owned",
                    "pre-owned": "Pre-Owned",
                    "preowned": "Pre-Owned",
                    "good": "Pre-Owned",
                    "fair": "Pre-Owned",
                    "poor": "Poor (Major flows)",
                    "damaged": "Poor (Major flows)"
                }
                
                mapped_condition = condition_mapping.get(field_value.lower())
                if mapped_condition:
                    validation_result["formatted_value"] = mapped_condition
                    validation_result["suggestions"].append(f"Mapped '{field_value}' to '{mapped_condition}'")
                else:
                    validation_result["is_valid"] = False
                    validation_result["errors"].append(f"Invalid condition. Valid options: {', '.join(valid_conditions)}")
                    
        elif field_name in ["primary_color", "secondary_color"]:
            # Color validation
            formatted_color = validate_and_format_poshmark_color(field_value)
            if formatted_color:
                validation_result["formatted_value"] = formatted_color
                if formatted_color != field_value:
                    validation_result["suggestions"].append(f"Formatted color from '{field_value}' to '{formatted_color}'")
            else:
                validation_result["is_valid"] = False
                validation_result["errors"].append(f"Invalid color '{field_value}' for Poshmark")
                # Suggest similar colors
                common_colors = ["Black", "White", "Gray", "Blue", "Red", "Green", "Pink", "Purple", "Brown", "Beige"]
                similar = [c for c in common_colors if field_value.lower() in c.lower() or c.lower() in field_value.lower()]
                if similar:
                    validation_result["suggestions"].extend([f"Did you mean '{color}'?" for color in similar[:3]])
                    
        elif field_name == "brand":
            # Brand validation and suggestions
            if len(field_value) < 2:
                validation_result["warnings"].append("Brand name seems very short")
            
            # Suggest proper capitalization
            formatted_brand = field_value.title()
            if formatted_brand != field_value:
                validation_result["formatted_value"] = formatted_brand
                validation_result["suggestions"].append(f"Consider proper capitalization: '{formatted_brand}'")
                
        elif field_name == "description":
            # Description validation
            if len(field_value) < 20:
                validation_result["warnings"].append("Description is quite short - consider adding more details")
                validation_result["suggestions"].extend([
                    "Add material information (cotton, polyester, etc.)",
                    "Mention fit or sizing details",
                    "Include care instructions",
                    "Describe any unique features"
                ])
            elif len(field_value) > 500:
                validation_result["warnings"].append("Description is very long - consider condensing key points")
                
        # Create structured response
        structured_data = {
            "type": "field_validation",
            "status": "success" if validation_result["is_valid"] else "error",
            "title": f"{field_name.replace('_', ' ').title()} Validation",
            "validation": validation_result,
            "listing": {
                "title": state.get("draft_data", {}).get("title", "Not set"),
                "brand": state.get("draft_data", {}).get("brand", "Not set"),
                "condition": map_condition_to_label(state.get("draft_data", {}).get("condition", "Not set")),
                "listing_price": state.get("draft_data", {}).get("resale_price", 0),
                "original_price": state.get("draft_data", {}).get("original_price", 0),
                "primary_color": state.get("draft_data", {}).get("primary_color", "Not set"),
                "secondary_color": state.get("draft_data", {}).get("secondary_color", "Not set"),
                "description": state.get("draft_data", {}).get("description", "No description"),
                "platform": state.get("draft_data", {}).get("platform", "Poshmark"),
                "area": state.get("draft_data", {}).get("area", "US"),
                "images_count": state.get("draft_data", {}).get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        # Create suggestions based on validation result
        suggestions = []
        if validation_result["is_valid"]:
            if validation_result["formatted_value"] != field_value:
                suggestions.append({
                    "id": "apply_formatted",
                    "command": f"update {field_name} to {validation_result['formatted_value']}",
                    "label": "Apply Formatted Value",
                    "variant": "primary"
                })
            suggestions.extend([
                {"id": "continue_editing", "command": "edit details", "label": "Continue Editing", "variant": "secondary"},
                {"id": "done", "command": "done", "label": "Done", "variant": "primary"}
            ])
        else:
            suggestions.extend([
                {"id": "try_again", "command": f"change {field_name}", "label": "Try Again", "variant": "secondary"},
                {"id": "skip_field", "command": "edit details", "label": "Skip This Field", "variant": "outline"}
            ])
            
        return f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(suggestions)} -->"""
        
    except Exception as e:
        return f"❌ Error validating field: {str(e)}"


@tool
def get_field_suggestions(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    field_name: str
) -> str:
    """
    Get intelligent suggestions for a specific field based on current listing data.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        field_name: The field to get suggestions for
        
    Returns:
        str: Structured suggestions for the field
    """
    try:
        draft_data = state.get("draft_data", {})
        suggestions_data = {
            "field_name": field_name,
            "suggestions": [],
            "examples": [],
            "tips": []
        }
        
        if field_name == "title":
            brand = draft_data.get("brand", "")
            condition = map_condition_to_label(draft_data.get("condition", ""))
            color = draft_data.get("primary_color", "")
            
            base_suggestions = []
            if brand:
                base_suggestions.append(f"{brand}")
            if color and color != "Not set":
                base_suggestions.append(f"{color}")
            if condition and condition != "Not set":
                base_suggestions.append(f"{condition}")
                
            if base_suggestions:
                suggestions_data["suggestions"] = [
                    f"{' '.join(base_suggestions)} Item",
                    f"Authentic {' '.join(base_suggestions)}",
                    f"Rare {' '.join(base_suggestions)}"
                ]
            
            suggestions_data["tips"] = [
                "Include brand name for better searchability",
                "Add descriptive keywords (vintage, rare, authentic)",
                "Keep under 50 characters for best platform compatibility",
                "Use title case for professional appearance"
            ]
            
        elif field_name == "description":
            brand = draft_data.get("brand", "")
            condition = map_condition_to_label(draft_data.get("condition", ""))
            
            suggestions_data["examples"] = [
                f"Beautiful {brand} item in {condition.lower()} condition. Perfect for any wardrobe!",
                f"Authentic {brand} piece. Great quality and style. Ships fast!",
                f"Stunning {brand} item. Excellent condition with no flaws. A must-have!"
            ]
            
            suggestions_data["tips"] = [
                "Mention material and care instructions",
                "Describe fit and sizing details",
                "Include any unique features or details",
                "Keep it positive and engaging",
                "Mention fast shipping or return policy"
            ]
            
        elif field_name in ["resale_price", "original_price"]:
            # Price suggestions based on brand and condition
            brand = draft_data.get("brand", "").lower()
            condition_value = draft_data.get("condition", 1)
            
            # Basic price ranges by brand tier
            price_ranges = {
                "luxury": {"new": (100, 500), "used": (50, 300)},
                "premium": {"new": (50, 200), "used": (25, 100)},
                "standard": {"new": (20, 80), "used": (10, 40)}
            }
            
            # Categorize brand
            luxury_brands = ["gucci", "prada", "louis vuitton", "chanel", "hermes"]
            premium_brands = ["nike", "adidas", "levi", "calvin klein", "tommy hilfiger"]
            
            brand_tier = "standard"
            if any(luxury in brand for luxury in luxury_brands):
                brand_tier = "luxury"
            elif any(premium in brand for premium in premium_brands):
                brand_tier = "premium"
                
            condition_category = "new" if condition_value <= 2 else "used"
            price_range = price_ranges[brand_tier][condition_category]
            
            suggestions_data["suggestions"] = [
                f"${price_range[0]} - ${price_range[1]} (typical range for {brand_tier} {condition_category} items)",
                f"${int((price_range[0] + price_range[1]) / 2)} (average price)",
                f"${price_range[0]} (competitive pricing)"
            ]
            
            suggestions_data["tips"] = [
                "Research similar items on the platform",
                "Consider condition when pricing",
                "Leave room for offers and negotiations",
                "Check recent sold listings for reference"
            ]
            
        elif field_name in ["primary_color", "secondary_color"]:
            # Color suggestions
            common_colors = [
                "Black", "White", "Gray", "Navy", "Blue", "Red", "Pink", 
                "Green", "Purple", "Brown", "Beige", "Cream", "Gold", "Silver"
            ]
            
            suggestions_data["suggestions"] = common_colors[:8]
            suggestions_data["tips"] = [
                "Use the most prominent color as primary",
                "Choose colors that match Poshmark's color options",
                "Be specific (Navy vs Blue, Cream vs White)",
                "Consider the color buyers would search for"
            ]
            
        elif field_name == "condition":
            suggestions_data["suggestions"] = [
                "New With Tags / Box",
                "New Without Tags / Box", 
                "Pre-Owned",
                "New With Defects"
            ]
            
            suggestions_data["tips"] = [
                "Be honest about condition to avoid returns",
                "New With Tags commands highest prices",
                "Pre-Owned is most common for used items",
                "Mention any defects in description"
            ]
            
        # Create structured response
        structured_data = {
            "type": "field_suggestions",
            "status": "info",
            "title": f"{field_name.replace('_', ' ').title()} Suggestions",
            "field_suggestions": suggestions_data,
            "listing": {
                "title": draft_data.get("title", "Not set"),
                "brand": draft_data.get("brand", "Not set"),
                "condition": map_condition_to_label(draft_data.get("condition", "Not set")),
                "listing_price": draft_data.get("resale_price", 0),
                "original_price": draft_data.get("original_price", 0),
                "primary_color": draft_data.get("primary_color", "Not set"),
                "secondary_color": draft_data.get("secondary_color", "Not set"),
                "description": draft_data.get("description", "No description"),
                "platform": draft_data.get("platform", "Poshmark"),
                "area": draft_data.get("area", "US"),
                "images_count": draft_data.get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        suggestions = [
            {"id": "apply_suggestion", "command": f"help me set {field_name}", "label": "Get More Help", "variant": "secondary"},
            {"id": "continue_editing", "command": "edit details", "label": "Continue Editing", "variant": "secondary"},
            {"id": "done", "command": "done", "label": "Done", "variant": "primary"}
        ]
        
        return f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(suggestions)} -->"""
        
    except Exception as e:
        return f"❌ Error getting suggestions: {str(e)}"


@tool
def bulk_update_fields(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    updates: str
) -> str:
    """
    Perform bulk updates on multiple fields with structured validation and feedback.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        updates: JSON string of field updates
        
    Returns:
        str: Structured bulk update results
    """
    try:
        import json
        
        # Parse the updates
        try:
            update_data = json.loads(updates)
        except json.JSONDecodeError:
            return "❌ Invalid JSON format for bulk updates"
            
        if not isinstance(update_data, dict):
            return "❌ Updates must be a JSON object"
            
        # Validate and process each field
        results = {
            "successful_updates": [],
            "failed_updates": [],
            "warnings": [],
            "total_fields": len(update_data)
        }
        
        staged_updates = {}
        
        for field_name, new_value in update_data.items():
            try:
                # Validate the field
                if field_name in ["resale_price", "original_price"]:
                    try:
                        validated_value = float(new_value)
                        if validated_value <= 0:
                            results["failed_updates"].append({
                                "field": field_name,
                                "value": new_value,
                                "error": "Price must be greater than 0"
                            })
                            continue
                    except ValueError:
                        results["failed_updates"].append({
                            "field": field_name,
                            "value": new_value,
                            "error": "Invalid price format"
                        })
                        continue
                        
                elif field_name == "condition":
                    numeric_value = map_condition_to_value(new_value)
                    if not isinstance(numeric_value, int):
                        results["failed_updates"].append({
                            "field": field_name,
                            "value": new_value,
                            "error": "Invalid condition value"
                        })
                        continue
                    validated_value = numeric_value
                    
                elif field_name in ["primary_color", "secondary_color"]:
                    formatted_color = validate_and_format_poshmark_color(new_value)
                    if not formatted_color:
                        results["failed_updates"].append({
                            "field": field_name,
                            "value": new_value,
                            "error": "Invalid color for Poshmark"
                        })
                        continue
                    validated_value = formatted_color
                    if formatted_color != new_value:
                        results["warnings"].append(f"Color '{new_value}' formatted to '{formatted_color}'")
                        
                else:
                    validated_value = new_value
                    
                # Add to staged updates
                old_value = state.get("draft_data", {}).get(field_name, "Not set")
                staged_updates[field_name] = validated_value
                
                results["successful_updates"].append({
                    "field": field_name,
                    "old_value": old_value,
                    "new_value": validated_value
                })
                
            except Exception as e:
                results["failed_updates"].append({
                    "field": field_name,
                    "value": new_value,
                    "error": str(e)
                })
                
        # Apply successful updates to staging
        if staged_updates:
            _update_staged_data(state, staged_updates)
            
        # Create structured response
        structured_data = {
            "type": "bulk_update",
            "status": "success" if results["successful_updates"] else "error",
            "title": f"Bulk Update Results ({len(results['successful_updates'])}/{results['total_fields']} successful)",
            "bulk_results": results,
            "listing": {
                "title": state.get("draft_data", {}).get("title", "Not set"),
                "brand": state.get("draft_data", {}).get("brand", "Not set"),
                "condition": map_condition_to_label(state.get("draft_data", {}).get("condition", "Not set")),
                "listing_price": state.get("draft_data", {}).get("resale_price", 0),
                "original_price": state.get("draft_data", {}).get("original_price", 0),
                "primary_color": state.get("draft_data", {}).get("primary_color", "Not set"),
                "secondary_color": state.get("draft_data", {}).get("secondary_color", "Not set"),
                "description": state.get("draft_data", {}).get("description", "No description"),
                "platform": state.get("draft_data", {}).get("platform", "Poshmark"),
                "area": state.get("draft_data", {}).get("area", "US"),
                "images_count": state.get("draft_data", {}).get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        suggestions = []
        if results["successful_updates"]:
            suggestions.extend([
                {"id": "show_updates", "command": "show staged updates", "label": "View Changes", "variant": "secondary"},
                {"id": "done", "command": "done", "label": "Done", "variant": "primary"}
            ])
        
        if results["failed_updates"]:
            suggestions.append({
                "id": "retry_failed", "command": "help me fix the failed updates", "label": "Fix Failed Updates", "variant": "secondary"
            })
            
        suggestions.append({
            "id": "continue_editing", "command": "edit details", "label": "Continue Editing", "variant": "outline"
        })
        
        return f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(suggestions)} -->"""
        
    except Exception as e:
        return f"❌ Error performing bulk update: {str(e)}"


@tool
def get_editing_templates(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    template_type: str = "general"
) -> str:
    """
    Get structured editing templates for common listing scenarios.
    
    Args:
        state: The current graph state
        tool_call_id: The ID of the tool call
        template_type: Type of template (general, clothing, electronics, etc.)
        
    Returns:
        str: Structured templates with examples
    """
    try:
        templates_data = {
            "template_type": template_type,
            "templates": [],
            "examples": [],
            "quick_actions": []
        }
        
        if template_type == "clothing":
            templates_data["templates"] = [
                {
                    "name": "Designer Clothing",
                    "fields": {
                        "title": "[Brand] [Item Type] in [Color] - [Condition]",
                        "description": "Authentic [Brand] [item]. Beautiful [color] color. [Condition] condition with [details]. Perfect for [occasion]. Ships same day!",
                        "tags": ["designer", "authentic", "luxury", "fashion"]
                    }
                },
                {
                    "name": "Casual Wear",
                    "fields": {
                        "title": "[Brand] [Item Type] - [Size] [Color]",
                        "description": "Comfortable [Brand] [item] in size [size]. Great for everyday wear. [Material] fabric. [Condition] condition.",
                        "tags": ["casual", "comfortable", "everyday"]
                    }
                },
                {
                    "name": "Vintage Style",
                    "fields": {
                        "title": "Vintage [Brand] [Item Type] - [Era/Style]",
                        "description": "Amazing vintage [Brand] piece from [era]. Unique [style] design. Perfect for vintage lovers and collectors!",
                        "tags": ["vintage", "retro", "collector", "unique"]
                    }
                }
            ]
            
        elif template_type == "electronics":
            templates_data["templates"] = [
                {
                    "name": "Smartphone",
                    "fields": {
                        "title": "[Brand] [Model] - [Storage] [Color] [Condition]",
                        "description": "[Brand] [model] in [condition] condition. [Storage] storage, [color] color. Includes [accessories]. Fast shipping!",
                        "tags": ["smartphone", "mobile", "tech", "electronics"]
                    }
                },
                {
                    "name": "Gaming",
                    "fields": {
                        "title": "[Brand] [Item] - [Condition] [Special Features]",
                        "description": "[Brand] [item] in [condition] condition. [Features]. Perfect for gaming enthusiasts. Ships with care!",
                        "tags": ["gaming", "console", "tech", "entertainment"]
                    }
                }
            ]
            
        else:  # general templates
            templates_data["templates"] = [
                {
                    "name": "Quick Sale",
                    "fields": {
                        "title": "[Brand] [Item] - Must Go!",
                        "description": "Great [Brand] [item] in [condition] condition. Priced to sell quickly. Don't miss out!",
                        "pricing_strategy": "competitive"
                    }
                },
                {
                    "name": "Premium Listing",
                    "fields": {
                        "title": "Authentic [Brand] [Item] - [Special Feature]",
                        "description": "Premium [Brand] [item]. Excellent quality and condition. [Special features]. Investment piece!",
                        "pricing_strategy": "premium"
                    }
                },
                {
                    "name": "Bundle Deal",
                    "fields": {
                        "title": "[Brand] Bundle - [Number] Items",
                        "description": "Amazing bundle deal! [Number] [Brand] items. Great value for money. Perfect for [target audience].",
                        "pricing_strategy": "bundle"
                    }
                }
            ]
            
        # Quick actions based on current listing
        draft_data = state.get("draft_data", {})
        brand = draft_data.get("brand", "")
        
        if brand:
            templates_data["quick_actions"] = [
                f"Apply {brand} premium template",
                f"Optimize for {brand} keywords",
                f"Set competitive {brand} pricing"
            ]
        else:
            templates_data["quick_actions"] = [
                "Apply quick sale template",
                "Use premium listing format",
                "Create bundle description"
            ]
            
        # Create structured response
        structured_data = {
            "type": "editing_templates",
            "status": "info",
            "title": f"{template_type.title()} Editing Templates",
            "templates": templates_data,
            "listing": {
                "title": draft_data.get("title", "Not set"),
                "brand": draft_data.get("brand", "Not set"),
                "condition": map_condition_to_label(draft_data.get("condition", "Not set")),
                "listing_price": draft_data.get("resale_price", 0),
                "original_price": draft_data.get("original_price", 0),
                "primary_color": draft_data.get("primary_color", "Not set"),
                "secondary_color": draft_data.get("secondary_color", "Not set"),
                "description": draft_data.get("description", "No description"),
                "platform": draft_data.get("platform", "Poshmark"),
                "area": draft_data.get("area", "US"),
                "images_count": draft_data.get('images_count', len(state.get("image_metadata", [])))
            }
        }
        
        suggestions = [
            {"id": "clothing_templates", "command": "show clothing templates", "label": "Clothing Templates", "variant": "secondary"},
            {"id": "electronics_templates", "command": "show electronics templates", "label": "Electronics Templates", "variant": "secondary"},
            {"id": "apply_template", "command": "help me apply a template", "label": "Apply Template", "variant": "primary"},
            {"id": "continue_editing", "command": "edit details", "label": "Continue Editing", "variant": "outline"}
        ]
        
        return f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(suggestions)} -->"""
        
    except Exception as e:
        return f"❌ Error getting templates: {str(e)}"
