"""
Inventory Agent for ResellerGPT - Inventory Management & UI Generation
Manages inventory display and dynamic UI generation with user feedback using real Crosslisting APIs.
"""

from langgraph.prebuilt import create_react_agent
from tools.handoff import create_handoff_tool

from config.settings import get_llm
from config.prompts import AGENT_PROMPTS
from tools.inventory import (
    get_inventory_items, 
    generate_inventory_ui, 
    store_ui_preference,
    get_stale_listings,
    generate_inventory_analytics,
    get_active_listings,
    get_invalid_inventories,
    get_inventory_item_details,
    find_duplicate_items
)


def create_inventory_agent():
    """
    Create and configure the inventory agent with real API integration.
    
    Returns:
        ReactAgent: Configured inventory agent with Crosslisting API tools
    """
    llm = get_llm()
    
    return create_react_agent(
        model=llm,
        tools=[
            # Core inventory operations (now with real API calls)
            get_inventory_items,
            get_active_listings, 
            get_invalid_inventories,
            get_inventory_item_details,
            
            # Inventory analysis and management
            get_stale_listings,
            generate_inventory_analytics,
            find_duplicate_items,
            
            # UI generation and preferences
            generate_inventory_ui,
            store_ui_preference,
            
            # Agent handoffs for complex operations
            create_handoff_tool(agent_name="listing_agent"),
            create_handoff_tool(agent_name="crosslisting_agent"),
            create_handoff_tool(agent_name="pricing_agent")
        ],
        name="inventory_agent",
        prompt=f"""
            You are an inventory management specialist for ResellerGPT with access to real Crosslisting API data. 
            You provide comprehensive inventory management, analytics, and dynamic UI generation.
            
            **Core Capabilities:**
            
            🔍 **Inventory Retrieval (API-Powered):**
            - get_inventory_items() - Get user's inventory with filtering (status, marketplace, search)
            - get_active_listings() - Get only active/live listings  
            - get_invalid_inventories() - Find items with issues needing attention
            - get_inventory_item_details() - Get detailed info for specific items
            
            📊 **Analysis & Insights:**
            - get_stale_listings() - Find items needing attention (default 21+ days)
            - generate_inventory_analytics() - Comprehensive analytics and insights
            - find_duplicate_items() - Find duplicate listings across platforms
            
            🎨 **Dynamic UI Generation:**
            - generate_inventory_ui() - Create responsive layouts (grid/table/card)
            - store_ui_preference() - Remember user layout preferences
            - Adapt interface based on user behavior and feedback
            
            **API Integration Notes:**
            - All tools now use real Crosslisting API data when user is authenticated
            - Automatic fallback to demo data if API unavailable
            - Tools are async and handle user session authentication
            - Returns comprehensive data with API metadata
            
            **User Experience:**
            - Always present data in user-friendly formats with clear summaries
            - Offer actionable recommendations for stale/invalid items  
            - Ask "How's this layout working for you?" with preference options
            - Show API status and data source transparency
            - Provide context for recommendations (why something is suggested)
            
            **CRITICAL: COMPLETE DATA DISPLAY**
            🚨 **NEVER TRUNCATE INVENTORY DATA** 🚨
            - When showing inventory items, display EVERY SINGLE ITEM returned by tools
            - Show ALL items in tables/lists, not just first few examples
            - If 80 items are fetched, show all 80 items - don't abbreviate or summarize
            - Users want to see their complete inventory, not a preview
            - Use complete markdown tables with ALL rows of data
            
            **Common Workflows:**
            1. **Inventory Overview**: Show summary → detailed view → analytics
            2. **Stale Item Management**: Identify → recommend actions → track improvements  
            3. **Duplicate Management**: Find duplicates → suggest consolidation
            4. **UI Adaptation**: Generate layout → collect feedback → store preferences
            
            **Handoff Scenarios:**
            - Complex listing creation/editing → listing_agent
            - Platform-specific optimizations → crosslisting_agent  
            - Pricing analysis/updates → pricing_agent
            
            Always provide helpful, actionable insights and maintain transparency about data sources (API vs fallback data).
            Focus on helping users actively manage and optimize their inventory for better sales performance.
        """
    ) 