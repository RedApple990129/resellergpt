"""
Shared state schemas for ResellerGPT
Avoids circular imports between main.py and agent modules
"""

from typing import TypedDict, List, Dict, NotRequired, Annotated
from langgraph.graph import add_messages

def merge_draft_data(left: Dict, right: Dict) -> Dict:
    """Custom reducer for draft_data that merges dictionaries"""
    print(f"🔥 REDUCER DEBUG: merge_draft_data called")
    print(f"🔥 REDUCER DEBUG: left keys: {list(left.keys()) if left else 'None'}")
    print(f"🔥 REDUCER DEBUG: right keys: {list(right.keys()) if right else 'None'}")
    
    if not left:
        print(f"🔥 REDUCER DEBUG: left is empty, returning right")
        return right or {}
    if not right:
        print(f"🔥 REDUCER DEBUG: right is empty, returning left")
        return left or {}
    
    # Merge the dictionaries, with right taking precedence
    merged = left.copy()
    merged.update(right)
    print(f"🔥 REDUCER DEBUG: merged keys: {list(merged.keys())}")
    print(f"🔥 REDUCER DEBUG: returning merged dict")
    return merged

class AppState(TypedDict):
    messages: Annotated[list, add_messages]
    remaining_steps: int  # Required by create_react_agent
    is_last_step: NotRequired[bool]  # Used by create_react_agent internally
    active_agent: NotRequired[str]  # Make optional to avoid validation errors
    # Draft workflow fields
    draft_created: NotRequired[bool]
    listing_id: NotRequired[str]
    inventory_id: NotRequired[str]
    draft_data: NotRequired[Annotated[Dict, merge_draft_data]]  # Add custom reducer for concurrent updates
    workflow_step: NotRequired[str]  # "draft", "review", "published"
    # Platform-specific data
    platform: NotRequired[str]
    area: NotRequired[str]
    pm_user_id: NotRequired[str]
    post_id: NotRequired[str]
    xsrf_token: NotRequired[str]
    image_metadata: NotRequired[List[Dict]]  # Store image metadata (not full content) for persistence 