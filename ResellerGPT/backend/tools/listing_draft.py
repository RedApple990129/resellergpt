"""
2-Step Listing Workflow for ResellerGPT - Draft and Publish separation
"""

import asyncio
import json
import uuid
from typing import Dict, List, Optional, Annotated
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import ToolMessage, AIMessage

from api.crosslisting_api_client import CrosslistingAPIClient
from tools.inventory import get_user_session_context
from tools.listing import get_uploaded_images, generate_inventory_id

# Note: Using dict state annotation to match create_react_agent expectations
# The actual AppState is defined in main.py and used by the StateGraph


@tool
def create_listing_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    platform: str = "Poshmark", 
    area: str = "us", 
    pm_user_id: str = None
) -> Command:
    """
    Create a listing draft (Steps 1-5) and show to user for review.
    Returns draft data for user to review before publishing.
    """
    try:
        print(f"🚀 Creating listing draft for {platform}...")
        print(f"🔍 DEBUG: create_listing_draft received state keys: {list(state.keys())}")
        print(f"🔍 DEBUG: Current messages count: {len(state.get('messages', []))}")
        
        # Get uploaded images from context
        image_files = get_uploaded_images()
        if not image_files:
            tool_message = ToolMessage(
                content="No images found in context",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content="No images found. Please upload images first.",
                name="listing_agent"
            )
            # Defensive message handling
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        # Run draft workflow (steps 1-5)
        result = asyncio.run(create_draft_workflow(image_files, platform, area, pm_user_id))
        
        if result["status"] == "error":
            tool_message = ToolMessage(
                content="Draft creation workflow failed",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content=f"❌ Draft creation failed: {result['error']}\n\nPlease try again or check your images and account settings.",
                name="listing_agent"
            )
            # Defensive message handling
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        # Extract draft data
        draft_data = result["draft_data"]
        
        # Import map_condition_to_label function
        from tools.crosslisting import map_condition_to_label
        
        # Create structured data for frontend
        structured_data = {
            "type": "listing",
            "status": "draft_created",
            "title": "Listing Draft Created!",
            "listing": {
                "title": draft_data.get('title', 'N/A'),
                "brand": draft_data.get('brand', 'N/A'),
                "condition": map_condition_to_label(draft_data.get('condition', 1)),
                "category": draft_data.get('category', {}).get('categoryName', 'N/A'),
                "size": draft_data.get('size', {}).get('sizeObj', {}).get('display', 'N/A'),
                "listing_price": draft_data.get('resale_price', 0),
                "original_price": draft_data.get('original_price', 0),
                "primary_color": draft_data.get('primary_color', 'N/A'),
                "secondary_color": draft_data.get('secondary_color', 'N/A'),
                "description": draft_data.get('description', 'No description available'),
                "platform": platform.title(),
                "area": area.upper(),
                "images_count": len(image_files)
            }
        }
        
        # Show draft to user with structured data and suggestions only
        draft_display = f"""🎉 Great! I've created your draft successfully!

<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "publish", "command": "publish", "label": "Publish Now", "variant": "primary"},
    {"id": "save_draft", "command": "save as draft", "label": "Save Draft", "variant": "outline"},
    {"id": "edit_details", "command": "edit details", "label": "Edit Details", "variant": "secondary"},
    {"id": "show_full", "command": "show full details", "label": "View All", "variant": "secondary"}
])} -->
"""
        
        # Extract lightweight image metadata for persistence (avoid context overflow)
        image_metadata = []
        for img in image_files:
            image_metadata.append({
                'name': img.get('name'),
                'mime_type': img.get('mime_type', 'image/jpeg')
                # Don't store 'content' - will reconstruct from file system
            })
        
        # Create ToolMessage with JSON payload (following langgraph_swarm pattern)
        payload = json.dumps({
            "status": "draft_created",
            "listing_id": result.get("listing_id"),
            "inventory_id": result.get("inventory_id"),
            "platform": platform,
            "area": area,
            "draft_data": draft_data,
            "image_metadata": image_metadata,  # Store only metadata, not full images
            "pm_user_id": result.get("pm_user_id"),  # Ensure pm_user_id is stored in ToolMessage
            "post_id": result.get("post_id"),
            "xsrf_token": result.get("xsrf_token")
        })
        tool_message = ToolMessage(
            content=payload,
            tool_call_id=tool_call_id,
        )
        
        # Create AIMessage for user-visible content (following langgraph_swarm pattern)
        ai_message = AIMessage(
            content=draft_display,
            name="listing_agent"
        )
        
        # Update messages list with both messages (defensive access)
        current_messages = state.get("messages", [])
        updated_messages = current_messages + [tool_message, ai_message]
        
        # Preserve existing active_agent if present
        updates = {
            "messages": updated_messages,
            "draft_created": True,
            "listing_id": result.get("listing_id"),
            "inventory_id": result.get("inventory_id"),
            "draft_data": draft_data,
            "workflow_step": "review",
            "platform": platform,
            "area": area,
            "pm_user_id": result.get("pm_user_id"),
            "post_id": result.get("post_id"),
            "xsrf_token": result.get("xsrf_token"),
            "image_metadata": image_metadata  # Store only metadata to avoid context overflow
        }
        
        # Preserve active_agent if it exists
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
        
        # DEBUG: Log what we're setting in state
        print(f"🔍 DEBUG: create_listing_draft setting state keys: {list(updates.keys())}")
        print(f"🔍 DEBUG: draft_created = {updates.get('draft_created')}")
        print(f"🔍 DEBUG: listing_id = {updates.get('listing_id')}")
        print(f"🔍 DEBUG: workflow_step = {updates.get('workflow_step')}")
        print(f"🔍 DEBUG: image_metadata stored = {len(updates.get('image_metadata', []))} image references")
        
        return Command(
            update=updates,
            graph=Command.PARENT,
        )
        
    except Exception as e:
        print(f"🚨 Exception in create_listing_draft: {str(e)}")
        tool_message = ToolMessage(
            content="Exception in draft creation",
            tool_call_id=tool_call_id,
        )
        ai_message = AIMessage(
            content=f"❌ Unexpected error during draft creation: {str(e)}\n\nPlease try again or contact support if the issue persists.",
            name="listing_agent"
        )
        # Defensive message handling
        current_messages = state.get("messages", [])
        updates = {
            "messages": current_messages + [tool_message, ai_message],
            "workflow_step": "error"
        }
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
            
        return Command(
            update=updates,
            graph=Command.PARENT,
        )


@tool  
def publish_listing_from_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Publish the listing from the current draft (Steps 6-14).
    Uses draft data stored in LangGraph state (persistent with ReAct agent).
    
    Since state persistence is now working correctly, we only rely on state data
    without any message parsing fallbacks.
    """
    try:
        # DEBUG: Log current state to understand what's available
        print(f"🔍 DEBUG: publish_listing_from_draft received state keys: {list(state.keys())}")
        print(f"🔍 DEBUG: draft_created = {state.get('draft_created')}")
        print(f"🔍 DEBUG: draft_data present = {bool(state.get('draft_data'))}")
        print(f"🔍 DEBUG: workflow_step = {state.get('workflow_step')}")
        
        # Get draft data from state (state persistence is now working correctly)
        # No need for message parsing fallback since state is reliable
        
        # Extract all draft data from state
        draft_data = state.get("draft_data")
        
        # 🔥 DETAILED DEBUG: Log the actual draft_data content to trace data flow
        print(f"🔥 DRAFT_DATA DEBUG: Received draft_data content:")
        if draft_data:
            for key, value in draft_data.items():
                print(f"   {key}: {value}")
        else:
            print("   draft_data is None or empty!")
        
        # 🔥 SPECIFIC CHECK: Look for the fields that should have been updated
        print(f"🔥 SPECIFIC VALUES CHECK:")
        print(f"   title: {draft_data.get('title') if draft_data else 'NO DRAFT_DATA'}")
        print(f"   resale_price: {draft_data.get('resale_price') if draft_data else 'NO DRAFT_DATA'}")
        print(f"   brand: {draft_data.get('brand') if draft_data else 'NO DRAFT_DATA'}")
        print(f"   condition_text: {draft_data.get('condition_text') if draft_data else 'NO DRAFT_DATA'}")
        listing_id = state.get("listing_id")
        platform = state.get("platform")
        area = state.get("area")
        pm_user_id = state.get("pm_user_id")
        post_id = state.get("post_id")
        xsrf_token = state.get("xsrf_token")
        
        # Restore images from metadata to context
        image_metadata = state.get("image_metadata")
        if image_metadata:
            user_session = get_user_session_context()
            if user_session:
                user_id = str(user_session.user.user_id)
                reconstructed_images = reconstruct_images_from_metadata(user_id, image_metadata)
                if reconstructed_images:
                    from tools.listing import set_uploaded_images
                    set_uploaded_images(reconstructed_images)
                    print(f"✅ DEBUG: Restored {len(reconstructed_images)} images from state metadata to context")
        
        # Check if we found draft data
        if not draft_data or not state.get("draft_created"):
            tool_message = ToolMessage(
                content="No draft data found in state",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **No draft found!** 

You need to create a draft first before publishing. Here's how:

1. **Say**: "create listing" or "list this item on poshmark"  
2. **Wait**: For the draft to be generated and shown to you
3. **Then say**: "publish" to publish the listing

**Current State:**
- Draft created: {state.get('draft_created', False)}
- Workflow step: {state.get('workflow_step', 'not set')}

Please start by creating a listing draft first! 🚀""",
                name="listing_agent"
            )
            # Defensive message handling
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        print(f"🚀 Publishing listing from draft...")
        print(f"🔍 DEBUG: Using listing_id={listing_id}, platform={platform}, area={area}")
        print(f"🔍 DEBUG: pm_user_id={pm_user_id}, post_id={post_id}, xsrf_token={xsrf_token}")
        
        # Run publish workflow (steps 6-14)
        result = asyncio.run(publish_workflow(
            listing_id, platform, area, pm_user_id, post_id, 
            xsrf_token, draft_data
        ))
        
        if result["status"] == "error":
            tool_message = ToolMessage(
                content="Publishing workflow failed",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content=f"❌ Publishing failed: {result['error']}\n\nPlease check your account settings and try again.",
                name="listing_agent"
            )
            # Defensive message handling
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        # Get the actual inventory ID from the result
        actual_inventory_id = result.get("listing_id", state.get("inventory_id"))

        # Create structured data for frontend
        structured_data = {
            "type": "listing",
            "status": "listing_published",
            "title": f"Publish Listing Successfully on {platform.title()}",
            "listing": {
                "title": draft_data.get('title', 'N/A'),
                "brand": draft_data.get('brand', 'N/A'),
                "condition": draft_data.get('condition_text', 'New With Tags'),
                "category": draft_data.get('category', {}).get('categoryName', 'N/A'),
                "size": draft_data.get('size', {}).get('sizeObj', {}).get('display', 'N/A'),
                "listing_price": draft_data.get('resale_price', 0),
                "original_price": draft_data.get('original_price', 0),
                "primary_color": draft_data.get('primary_color', 'N/A'),
                "secondary_color": draft_data.get('secondary_color', 'N/A'),
                "description": draft_data.get('description', 'No description available'),
                "platform": platform.title(),
                "area": area.upper(),
                "images_count": len(draft_data.get('image_metadata', []))
            }
        }
        
        # Show success message
        success_message = f"""
🎉 LISTING PUBLISHED SUCCESSFULLY!

Your listing is now live and ready for buyers! 🛍️
Check your {platform.title()} dashboard to track views and likes.

<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "show_full", "command": "show full details", "label": "See complete listing information", "variant": "secondary"},
    {"id": "edit_details", "command": "edit details", "label": "Make changes to your listing", "variant": "secondary"},
    {"id": "create_new", "command": "create new listing", "label": "Start fresh with new images", "variant": "primary"}
])} -->
"""
        
        # Create ToolMessage for internal tracking
        tool_message = ToolMessage(
            content="Listing published successfully",
            tool_call_id=tool_call_id,
        )
        
        # Create AIMessage for user-visible content
        ai_message = AIMessage(
            content=success_message,
            name="listing_agent"
        )
        
        # Defensive message handling
        current_messages = state.get("messages", [])
        updates = {
            "messages": current_messages + [tool_message, ai_message],
            "workflow_step": "published",
            "listing_id": actual_inventory_id,  # Update with actual inventory ID
            "inventory_id": actual_inventory_id  # Update with actual inventory ID
        }
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
            
        return Command(
            update=updates,
            graph=Command.PARENT,
        )
        
    except Exception as e:
        print(f"🚨 Exception in publish_listing_from_draft: {str(e)}")
        tool_message = ToolMessage(
            content="Exception in publishing workflow",
            tool_call_id=tool_call_id,
        )
        ai_message = AIMessage(
            content=f"❌ Unexpected error during publishing: {str(e)}\n\nPlease try again or contact support if the issue persists.",
            name="listing_agent"
        )
        # Defensive message handling
        current_messages = state.get("messages", [])
        updates = {
            "messages": current_messages + [tool_message, ai_message],
            "workflow_step": "error"
        }
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
            
        return Command(
            update=updates,
            graph=Command.PARENT,
        )


@tool  
def save_listing_as_draft(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Save the listing as a draft without publishing (Steps 6-8 only).
    Saves inventory and uploads assets but doesn't publish to marketplace.
    """
    try:
        # DEBUG: Log current state
        print(f"📝 DEBUG: save_listing_as_draft received state keys: {list(state.keys())}")
        print(f"📝 DEBUG: draft_created = {state.get('draft_created')}")
        print(f"📝 DEBUG: draft_data present = {bool(state.get('draft_data'))}")
        print(f"📝 DEBUG: workflow_step = {state.get('workflow_step')}")
        
        # Get draft data from state and apply any staged updates
        base_draft_data = state.get("draft_data", {})
        
        # Import the staging functions to apply updates
        from tools.crosslisting import _apply_staged_updates_to_draft, _clear_staged_data
        
        # Apply staged updates to get the current draft data
        draft_data = _apply_staged_updates_to_draft(state, base_draft_data)
        
        print(f"📝 DEBUG: Applied staged updates before saving draft")
        print(f"📝 DEBUG: Final draft data for saving:")
        if draft_data:
            for key, value in draft_data.items():
                print(f"   {key}: {value}")
        
        # Clear staged updates since we're applying them
        _clear_staged_data(state)
        
        # Get required parameters for draft saving
        listing_id = state.get("listing_id")
        platform = state.get("platform", "Poshmark")
        area = state.get("area", "us")
        pm_user_id = state.get("pm_user_id")
        post_id = state.get("post_id")
        xsrf_token = state.get("xsrf_token")
        
        # Check if we found draft data
        if not draft_data or not state.get("draft_created"):
            tool_message = ToolMessage(
                content="No draft data found in state",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **No draft found!** 

You need to create a draft first before saving. Here's how:

1. **Say**: "create listing" or "list this item on poshmark"  
2. **Wait**: For the draft to be generated and shown to you
3. **Then say**: "save as draft" to save without publishing

**Current State:**
- Draft created: {state.get('draft_created', False)}
- Workflow step: {state.get('workflow_step', 'not set')}

Please start by creating a listing draft first! 🚀""",
                name="listing_agent"
            )
            
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        # Restore images from metadata to context before running workflow
        image_metadata = state.get("image_metadata")
        if image_metadata:
            user_session = get_user_session_context()
            if user_session:
                user_id = str(user_session.user.user_id)
                reconstructed_images = reconstruct_images_from_metadata(user_id, image_metadata)
                if reconstructed_images:
                    from tools.listing import set_uploaded_images
                    set_uploaded_images(reconstructed_images)
                    print(f"✅ DEBUG: Restored {len(reconstructed_images)} images from state metadata for draft save")
        
        print(f"📝 Saving listing as draft...")
        print(f"🔍 DEBUG: Using listing_id={listing_id}, platform={platform}, area={area}")
        print(f"🔍 DEBUG: pm_user_id={pm_user_id}, post_id={post_id}")
        
        # Run draft-only workflow (steps 6-8)
        result = asyncio.run(draft_only_workflow(
            listing_id, platform, area, pm_user_id, post_id, 
            xsrf_token, draft_data
        ))
        
        if result["status"] == "error":
            tool_message = ToolMessage(
                content=f"Draft save failed: {result.get('error')}",
                tool_call_id=tool_call_id,
            )
            
            ai_message = AIMessage(
                content=f"""❌ **Draft Save Failed**

{result.get('error')}

Please try again or contact support if the issue persists.""",
                name="listing_agent"
            )
            
            current_messages = state.get("messages", [])
            return Command(
                update={
                    "messages": current_messages + [tool_message, ai_message],
                    "workflow_step": "error"
                },
                graph=Command.PARENT,
            )
        
        # Success
        workflow_steps = result.get("workflow_steps", [])
        steps_text = "\n".join([f"• {step}" for step in workflow_steps])
        
        tool_message = ToolMessage(
            content="Draft saved successfully",
            tool_call_id=tool_call_id,
        )

        # Import map_condition_to_label function
        from tools.crosslisting import map_condition_to_label
        
        # Create structured data for frontend
        structured_data = {
            "type": "listing",
            "status": "listing_drafted",
            "title": "Listing saved in CL Draft Successfully",
            "listing": {
                "title": draft_data.get('title', 'N/A'),
                "brand": draft_data.get('brand', 'N/A'),
                "condition": map_condition_to_label(draft_data.get('condition', 1)),
                "category": draft_data.get('category', {}).get('categoryName', 'N/A'),
                "size": draft_data.get('size', {}).get('sizeObj', {}).get('display', 'N/A'),
                "listing_price": draft_data.get('resale_price', 0),
                "original_price": draft_data.get('original_price', 0),
                "primary_color": draft_data.get('primary_color', 'N/A'),
                "secondary_color": draft_data.get('secondary_color', 'N/A'),
                "description": draft_data.get('description', 'No description available'),
                "platform": platform.title(),
                "area": area.upper(),
                "images_count": len(draft_data.get('image_metadata', []))
            }
        }
        
        ai_message = AIMessage(
            content=f"""📝 DRAFT SAVED SUCCESSFULLY!

<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps([
    {"id": "show_full", "command": "show full details", "label": "See complete listing information", "variant": "secondary"},
    {"id": "publish", "command": "publish", "label": "Make listing live on marketplace", "variant": "primary"},
    {"id": "edit_details", "command": "edit details", "label": "Make changes to your draft", "variant": "secondary"},
    {"id": "create_new", "command": "create new listing", "label": "Start fresh with new images", "variant": "secondary"}
])} -->

Your draft is saved in your inventory for later 🎉""",
            name="listing_agent"
        )
        
        # Get the actual inventory ID from the result
        actual_inventory_id = result.get("listing_id", state.get("inventory_id"))
        
        current_messages = state.get("messages", [])
        return Command(
            update={
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "draft_saved",
                "draft_saved": True,
                "listing_id": actual_inventory_id,  # Update with actual inventory ID
                "inventory_id": actual_inventory_id  # Update with actual inventory ID
            },
            graph=Command.PARENT,
        )
        
    except Exception as e:
        print(f"❌ Error in save_listing_as_draft: {str(e)}")
        import traceback
        traceback.print_exc()
        
        tool_message = ToolMessage(
            content=f"Error saving draft: {str(e)}",
            tool_call_id=tool_call_id,
        )
        
        ai_message = AIMessage(
            content=f"""❌ **Error Saving Draft**

An error occurred while saving your draft: {str(e)}

Please try again or contact support if the issue persists.""",
            name="listing_agent"
        )
        
        current_messages = state.get("messages", [])
        return Command(
            update={
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            },
            graph=Command.PARENT,
        )


async def create_draft_workflow(image_files: List[Dict], platform: str, area: str, pm_user_id: str) -> Dict:
    """
    Execute the draft creation workflow (Steps 1-5).
    Returns draft data for user review.
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "error": "User session not found"}

        user_id = str(user_session.user.user_id)
        inventory_id = generate_inventory_id()
        market = f"{platform}_{area}"
        
        print(f"🔄 Starting draft workflow for {market}")
        
        # Initialize API client
        api_client = CrosslistingAPIClient()
        
        # Resolve pm_user_id if needed
        if platform.lower() == "poshmark" and not pm_user_id:
            pm_user_id = await resolve_pm_user_id(user_session, area)
            if not pm_user_id:
                return {
                    "status": "error", 
                    "error": f"No Poshmark user ID found for area '{area}'. Please link your Poshmark account first."
                }
        
        # Step 1: Create Poshmark listing draft
        post_id = None
        xsrf_token = None
        if platform.lower() == "poshmark":
            print("📝 Step 1: Creating Poshmark listing draft...")
            draft_result = await api_client.create_poshmark_listing_draft(user_id, pm_user_id)
            if not draft_result["success"]:
                return {"status": "error", "error": draft_result.get("error")}
            
            post_id = draft_result.get("post_id")
            xsrf_token = draft_result.get("xsrf")
            print(f"✅ Draft created - Post ID: {post_id}")
        
        # Step 2: Upload images for smart filling
        print("📤 Step 2: Uploading images for smart filling...")
        upload_result = await api_client.upload_images_for_smart_filling(user_id, image_files, inventory_id)
        if not upload_result["success"]:
            return {"status": "error", "error": upload_result.get("error")}
        
        images_uploaded = upload_result.get("file_paths", [])
        parent_dir = upload_result.get("parent_dir", "")
        print(f"✅ Images uploaded: {len(images_uploaded)} files")
        
        # Step 3a: Generate basic details from image
        print("🤖 Step 3a: Generating basic details from images...")
        details_result = await api_client.generate_details_from_image(
            user_id, images_uploaded, market, condition="New With Tags / Box", inventory_id=inventory_id
        )
        if not details_result["success"]:
            await api_client.delete_images_for_smart_filling(user_id, parent_dir)
            return {"status": "error", "error": details_result.get("error")}
        
        generated_details = details_result.get("data", {})
        print(f"✅ Basic details generated: {generated_details.get('title', 'No title')}")
        
        # Step 3b: Generate category and size information
        print("🤖 Step 3b: Generating category and size information...")
        formatted_market = f"{platform.title()}_{area}"
        category_result = await api_client.generate_category_from_image(
            user_id, images_uploaded, formatted_market, condition="New With Tags / Box", inventory_id=inventory_id
        )
        if not category_result["success"]:
            await api_client.delete_images_for_smart_filling(user_id, parent_dir)
            return {"status": "error", "error": category_result.get("error")}
        
        category_details = category_result.get("data", {})
        print(f"✅ Category details generated: {category_details.get('category', {}).get('categoryName', 'No category')}")
        
        # Merge both results
        generated_details.update(category_details)
        
        # Step 4: Get Poshmark discount (if Poshmark)
        discount_data = {}
        if platform.lower() == "poshmark":
            print("💰 Step 4: Getting Poshmark discount...")
            price_amount = int(generated_details.get("resale_price", 25) * 100)
            discount_result = await api_client.get_poshmark_discount(user_id, pm_user_id, price_amount, post_id)
            if discount_result["success"]:
                discount_data = discount_result.get("data", [])
                print(f"✅ Discount options: {len(discount_data)} available")
        
        # Step 5: Clean up temporary analysis files
        print("🧹 Step 5: Cleaning up temporary files...")
        await api_client.delete_images_for_smart_filling(user_id, parent_dir)
        
        # Prepare draft data
        draft_data = {
            "title": generated_details.get("title", ""),
            "description": generated_details.get("description", ""),
            "brand": generated_details.get("brand", ""),
            "condition": 1,
            "condition_text": "New With Tags / Box",
            "primary_color": generated_details.get("primary_color", ""),
            "secondary_color": generated_details.get("secondary_color", ""),
            "resale_price": generated_details.get("resale_price", 25),
            "original_price": generated_details.get("original_price", 50),
            "category": generated_details.get("category", {}),
            "size": generated_details.get("size", {}),
            "discount_data": discount_data,
            "platform": platform,
            "area": area,
            "images_count": len(image_files)
        }
        
        return {
            "status": "success",
            "draft_data": draft_data,
            "listing_id": inventory_id,
            "inventory_id": inventory_id,
            "pm_user_id": pm_user_id,
            "post_id": post_id,
            "xsrf_token": xsrf_token,
            "workflow_steps": [
                "✅ Draft created",
                "✅ Images uploaded",
                "✅ Basic details generated", 
                "✅ Category & size generated",
                "✅ Discount retrieved" if platform.lower() == "poshmark" else "⏭️ Discount (N/A)",
                "✅ Temporary files cleaned"
            ]
        }
        
    except Exception as e:
        print(f"🚨 Exception in create_draft_workflow: {str(e)}")
        return {"status": "error", "error": str(e)}


async def draft_only_workflow(listing_id: str, platform: str, area: str, pm_user_id: str,
                              post_id: str, xsrf_token: str, draft_data: Dict) -> Dict:
    """
    Execute the draft-only workflow (Steps 6-9 only, no publishing).
    Saves inventory, uploads assets, saves Poshmark inventory, but doesn't publish to marketplace.
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "error": "User session not found"}

        user_id = str(user_session.user.user_id)
        formatted_market = f"{platform.title()}_{area}"
        
        print(f"📝 Starting draft-only workflow for {formatted_market}")
        
        # Initialize API client
        api_client = CrosslistingAPIClient()
        
        # Get uploaded images
        image_files = get_uploaded_images()
        if not image_files:
            return {"status": "error", "error": "No images found for draft"}
        
        # Step 6: Check publish availability
        print("🔍 Step 6: Checking publish availability...")
        availability_result = await api_client.check_publish_availability(user_id, formatted_market)
        if not availability_result.get("success", False):
            return {"status": "error", "error": f"Publishing not available for {formatted_market}"}
        print(f"✅ Publishing available for {formatted_market}")
        
        # Prepare listing data from draft
        listing_data = {
            **draft_data,
            "asset_names": [f"image_{i}.jpg" for i in range(len(image_files))],
            "incomplete_markets": [f"{platform}_{area}"],
            "status": "draft"  # Important: Mark as draft, not published
        }
        
        # Step 7: Save inventory
        print("💾 Step 7: Saving inventory...")
        save_result = await api_client.save_inventory(user_id, listing_data, listing_id)
        if not save_result["success"]:
            return {"status": "error", "error": save_result.get("error")}
        
        # Extract the real inventory ID from the response
        actual_listing_id = save_result.get("listing_id", listing_id)
        print(f"✅ Inventory saved with UUID: {listing_id}, actual ID: {actual_listing_id}")
        
        # Step 8: Upload assets to S3
        print("☁️ Step 8: Uploading assets to S3...")
        s3_result = await api_client.upload_assets_to_s3(user_id, actual_listing_id, listing_data["asset_names"], image_files)
        if not s3_result["success"]:
            return {"status": "error", "error": s3_result.get("error")}
        
        # Extract S3 data
        s3_data = s3_result.get("data", [])
        s3_keys = []
        
        for result_item in s3_data:
            if isinstance(result_item, list):
                for key_obj in result_item:
                    if isinstance(key_obj, dict) and "key" in key_obj:
                        key_value = key_obj["key"]
                        if key_value and not key_value.startswith("http"):
                            s3_keys.append(key_value)
        
        print(f"✅ Assets uploaded to S3: {len(s3_keys)} files")
        
        # Step 9: Save Poshmark inventory
        print("🔖 Step 9: Saving Poshmark inventory...")
        pm_save_result = await api_client.save_poshmark_inventory(user_id, actual_listing_id, pm_user_id, area, listing_data)
        if not pm_save_result["success"]:
            return {"status": "error", "error": pm_save_result.get("error")}
        
        # Draft saved successfully - no publishing steps
        return {
            "status": "success",
            "workflow_steps": [
                "✅ Publishing availability checked",
                "✅ Inventory saved as draft",
                "✅ Assets uploaded to S3",
                "✅ Poshmark inventory saved",
                "📝 Draft ready - not published to marketplace"
            ],
            "listing_id": actual_listing_id,
            "draft_saved": True
        }
        
    except Exception as e:
        print(f"❌ Error in draft workflow: {str(e)}")
        return {"status": "error", "error": str(e)}


async def publish_workflow(listing_id: str, platform: str, area: str, pm_user_id: str, 
                          post_id: str, xsrf_token: str, draft_data: Dict) -> Dict:
    """
    Execute the publishing workflow (Steps 6-14).
    """
    try:
        # Initialize actual_listing_id to ensure it's always in scope
        actual_listing_id = listing_id
        
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "error": "User session not found"}

        user_id = str(user_session.user.user_id)
        formatted_market = f"{platform.title()}_{area}"
        
        print(f"🔄 Starting publish workflow for {formatted_market}")
        
        # Initialize API client
        api_client = CrosslistingAPIClient()
        
        # Get uploaded images again
        image_files = get_uploaded_images()
        if not image_files:
            return {"status": "error", "error": "No images found for publishing"}
        
        # Step 6: Check publish availability
        print("🔍 Step 6: Checking publish availability...")
        availability_result = await api_client.check_publish_availability(user_id, formatted_market)
        if not availability_result.get("success", False):
            return {"status": "error", "error": f"Publishing not available for {formatted_market}"}
        print(f"✅ Publishing available for {formatted_market}")
        
        # Prepare listing data from draft
        listing_data = {
            **draft_data,
            "asset_names": [f"image_{i}.jpg" for i in range(len(image_files))],  # Will be updated after upload
            "incomplete_markets": [f"{platform}_{area}"],
        }
        
        # Step 7: Save inventory
        print("💾 Step 7: Saving inventory...")
        save_result = await api_client.save_inventory(user_id, listing_data, listing_id)
        if not save_result["success"]:
            return {"status": "error", "error": save_result.get("error")}
        
        # Extract the real inventory ID from the response (this is the integer ID needed for Poshmark)
        actual_listing_id = save_result.get("listing_id", listing_id)
        print(f"✅ Inventory saved with UUID: {listing_id}, actual ID: {actual_listing_id}")
        
        # Step 8: Upload assets to S3
        print("☁️ Step 8: Uploading assets to S3...")
        s3_result = await api_client.upload_assets_to_s3(user_id, actual_listing_id, listing_data["asset_names"], image_files)
        if not s3_result["success"]:
            return {"status": "error", "error": s3_result.get("error")}
        
        # Extract S3 keys
        s3_data = s3_result.get("data", [])
        s3_keys = []
        image_s3_keys = []
        
        for result_item in s3_data:
            if isinstance(result_item, list):
                for key_obj in result_item:
                    if isinstance(key_obj, dict) and "key" in key_obj:
                        key_value = key_obj["key"]
                        if key_value and not key_value.startswith("http"):
                            s3_keys.append(key_value)
                            if "thumb" not in key_value:
                                image_s3_keys.append(key_value)
        
        print(f"✅ Assets uploaded to S3: {len(s3_keys)} files")
        
                # Continue with platform-specific publishing (steps 9-14)
        if platform.lower() == "poshmark":
            poshmark_result = await publish_poshmark_steps(
                api_client, user_id, actual_listing_id, pm_user_id, area, 
                listing_data, post_id, xsrf_token, s3_keys, image_s3_keys, formatted_market
            )
            if poshmark_result["status"] == "error":
                return poshmark_result
            
            workflow_steps = poshmark_result["workflow_steps"]
            # Update actual_listing_id from Poshmark result if available
            actual_listing_id = poshmark_result.get("listing_id", actual_listing_id)
        else:
            workflow_steps = [
                "⏭️ Platform-specific steps (coming soon)"
            ]

        return {
            "status": "success",
            "workflow_steps": [
                "✅ Publishing available",
                "✅ Inventory saved",
                "✅ Assets uploaded"
            ] + workflow_steps,
            "listing_id": actual_listing_id
        }
        
    except Exception as e:
        print(f"🚨 Exception in publish_workflow: {str(e)}")
        return {"status": "error", "error": str(e)}


async def publish_poshmark_steps(api_client, user_id: str, listing_id: str, pm_user_id: str, 
                                area: str, listing_data: Dict, post_id: str, xsrf_token: str,
                                s3_keys: List[str], image_s3_keys: List[str], formatted_market: str) -> Dict:
    """Execute Poshmark-specific publishing steps (9-14)"""
    
    try:
        # Step 9: Save Poshmark inventory
        print("🔖 Step 9: Saving Poshmark inventory...")
        pm_save_result = await api_client.save_poshmark_inventory(user_id, listing_id, pm_user_id, area, listing_data)
        if not pm_save_result["success"]:
            raise Exception(pm_save_result.get("error"))
        
        # Step 10: Add publish log
        print("📝 Step 10: Adding publish log...")
        thumb_keys = [key for key in s3_keys if "thumb" in key]
        publish_s3_key = thumb_keys[0] if thumb_keys else s3_keys[0] if s3_keys else None
        
        if not publish_s3_key:
            raise Exception("No S3 keys available for publish log")
        
        log_result = await api_client.add_publish_log(
            user_id, listing_id, publish_s3_key, 
            listing_data.get("title", ""), [formatted_market], "add"
        )
        if not log_result["success"]:
            raise Exception(log_result.get("error"))
        
        # Step 11: Download assets
        print("⬇️ Step 11: Downloading assets...")
        if image_s3_keys:
            download_result = await api_client.download_assets(user_id, listing_id, image_s3_keys)
            if not download_result["success"]:
                raise Exception(download_result.get("error"))
            downloaded_files = download_result.get("data", [])
        else:
            downloaded_files = []
        
        # Step 12: Publish on Poshmark
        print("🚀 Step 12: Publishing on Poshmark...")
        print(f"🔍 DEBUG: Step 12 parameters - pm_user_id: {pm_user_id}, post_id: {post_id}, area: {area}")
        
        # Validate pm_user_id before making API call
        if not pm_user_id:
            raise Exception(f"pm_user_id is required but got: {pm_user_id}")
        
        publish_result = await api_client.publish_inventory_on_poshmark(
            user_id, listing_id, pm_user_id, post_id, xsrf_token, 
            listing_data, downloaded_files, area
        )
        if not publish_result["success"]:
            raise Exception(publish_result.get("error"))
        
        # Step 13: Delete inventory asset directory
        print("🗑️ Step 13: Cleaning up asset directory...")
        cleanup_result = await api_client.delete_inventory_asset_dir(user_id, listing_id)
        if not cleanup_result["success"]:
            raise Exception(cleanup_result.get("error"))
        
        # Step 14: Update publish log
        print("✅ Step 14: Updating publish log...")
        update_result = await api_client.update_publish_log(user_id, listing_id, [formatted_market], [formatted_market])
        print("="*50, "\n", f"🔍 DEBUG: Step 14 result: {update_result}")
        if not update_result["success"]:
            raise Exception(update_result.get("error"))
        
        return {
            "status": "success",
            "workflow_steps": [
                "✅ Poshmark inventory saved",
                "✅ Publish log added", 
                "✅ Assets downloaded",
                "✅ Published on Poshmark",
                "✅ Asset directory cleaned",
                "✅ Publish log updated"
            ],
            # "listing_id": actual_listing_id  # Return the actual inventory ID
        }
        
    except Exception as e:
        print(f"❌ Error in Poshmark steps: {str(e)}")
        return {"status": "error", "error": str(e)}


@tool
def create_and_publish_listing(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    platform: str = "Poshmark", 
    area: str = "us"
) -> Command:
    """
    WORKAROUND: Create and publish listing in one step to avoid state persistence issues.
    This bypasses the 2-step workflow and completes everything in a single request.
    """
    try:
        print(f"🚀 Creating and publishing listing in one step for {platform}...")
        
        # Get uploaded images from context
        image_files = get_uploaded_images()
        if not image_files:
            tool_message = ToolMessage(
                content="No images found in context",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content="❌ No images found. Please upload images first.",
                name="listing_agent"
            )
            current_messages = state.get("messages", [])
            updates = {
                "messages": current_messages + [tool_message, ai_message],
                "workflow_step": "error"
            }
            if "active_agent" in state:
                updates["active_agent"] = state["active_agent"]
                
            return Command(
                update=updates,
                graph=Command.PARENT,
            )
        
        # Use the legacy single-step function as workaround
        from tools.listing import create_listing_for_product
        result = create_listing_for_product(platform, area)
        
        if result.get("status") == "error":
            tool_message = ToolMessage(
                content="Single-step workflow failed",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content=f"❌ Listing creation failed: {result.get('error', 'Unknown error')}\n\nPlease check your images and account settings.",
                name="listing_agent"
            )
        else:
            tool_message = ToolMessage(
                content="Single-step listing created and published",
                tool_call_id=tool_call_id,
            )
            ai_message = AIMessage(
                content=f"""🎉 **LISTING CREATED & PUBLISHED SUCCESSFULLY!**

**Method:** Single-step workaround (bypassed state persistence issue)
**Platform:** {platform.title()}
**Result:** {result.get('message', 'Listing completed')}

Your listing is now live! 🛍️

**Note:** This used the legacy single-step workflow to avoid the session persistence issue. The 2-step workflow will be fixed in a future update.""",
                name="listing_agent"
            )
        
        # Update state
        current_messages = state.get("messages", [])
        updates = {
            "messages": current_messages + [tool_message, ai_message],
            "workflow_step": "published" if result.get("status") != "error" else "error"
        }
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
            
        return Command(
            update=updates,
            graph=Command.PARENT,
        )
        
    except Exception as e:
        print(f"🚨 Exception in create_and_publish_listing: {str(e)}")
        tool_message = ToolMessage(
            content="Exception in single-step workflow",
            tool_call_id=tool_call_id,
        )
        ai_message = AIMessage(
            content=f"❌ Unexpected error: {str(e)}\n\nPlease try again or contact support.",
            name="listing_agent"
        )
        current_messages = state.get("messages", [])
        updates = {
            "messages": current_messages + [tool_message, ai_message],
            "workflow_step": "error"
        }
        if "active_agent" in state:
            updates["active_agent"] = state["active_agent"]
            
        return Command(
            update=updates,
            graph=Command.PARENT,
        )


@tool
def show_full_listing_details(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Show comprehensive details of the current listing/draft including all fields and metadata.
    
    Args:
        state: The current graph state containing draft_data
        tool_call_id: The ID of the tool call
        
    Returns:
        Command: Command with tool and AI messages containing structured data only
    """
    try:
        draft_data = state.get("draft_data", {})
        if not draft_data:
            tool_message = ToolMessage(
                content="❌ No listing data found. Please create a listing first.",
                tool_call_id=tool_call_id,
                name="show_full_listing_details"
            )
            ai_message = AIMessage(
                content="❌ No listing data found. Please create a listing first.",
                name="listing_agent"
            )
            return Command(update={"messages": [tool_message, ai_message]})
        
        # Format category display
        def format_category_display(category_data):
            if not category_data or not isinstance(category_data, dict):
                return "Not set"
            dept = category_data.get('departmentName', '')
            cat = category_data.get('categoryName', '')  
            subcat = category_data.get('subCategoryName', '')
            parts = [p for p in [dept, cat, subcat] if p]
            return ' > '.join(parts) if parts else "Not set"

        # Format size display
        def format_size_display(size_data):
            if not size_data or not isinstance(size_data, dict):
                return "N/A"
            size_obj = size_data.get('sizeObj', {})
            if isinstance(size_obj, dict):
                display = size_obj.get('display', '')
                display_with_system = size_obj.get('display_with_size_system', '')
                return display_with_system or display or "N/A"
            return "N/A"

        # Format discount options
        def format_discount_options(discount_data):
            if not discount_data or not isinstance(discount_data, list):
                return "No discount options available"
            
            lines = []
            for discount in discount_data:
                label = discount.get('label', 'Unknown')
                enabled = "✅ Available" if discount.get('enabled', False) else "❌ Not available"
                if discount.get('footer_message'):
                    lines.append(f"  • {label}: {enabled} ({discount['footer_message']})")
                else:
                    lines.append(f"  • {label}: {enabled}")
            return "\n".join(lines) if lines else "No discount options available"

        # Get platform and status info
        platform = state.get("platform", "Unknown")
        area = state.get("area", "").upper()
        workflow_step = state.get("workflow_step", "Unknown")
        listing_id = state.get("listing_id", "N/A")
        inventory_id = state.get("inventory_id", "N/A")
        
        # Determine status
        if workflow_step == "published":
            status = "🟢 PUBLISHED (Live on marketplace)"
        elif workflow_step == "draft":
            status = "🟡 DRAFT (Saved, not published)"
        elif workflow_step == "review":
            status = "🔵 READY TO PUBLISH"
        else:
            status = f"🔄 {workflow_step.upper()}"

        # Create structured data for comprehensive listing details
        def safe_float(value, default=0):
            try:
                return float(value) if value and str(value) != "Not set" else default
            except (ValueError, TypeError):
                return default

        # Import map_condition_to_label function if not already imported
        from tools.crosslisting import map_condition_to_label

        structured_data = {
            "type": "listing",
            "status": "info",
            "title": "Complete Listing Details",
            "listing": {
                "title": draft_data.get('title', 'Not set'),
                "brand": draft_data.get('brand', 'Not set'),
                "condition": map_condition_to_label(draft_data.get('condition', 1)),
                "category": format_category_display(draft_data.get('category')),
                "size": format_size_display(draft_data.get('size')),
                "listing_price": safe_float(draft_data.get('resale_price', 0)),
                "original_price": safe_float(draft_data.get('original_price', 0)),
                "primary_color": draft_data.get('primary_color', 'Not set'),
                "secondary_color": draft_data.get('secondary_color', 'Not set'),
                "description": draft_data.get('description', 'No description'),
                "platform": f"{platform} ({area})",
                "area": area,
                "images_count": draft_data.get('images_count', 0)
            }
        }

        # Create suggestions without offer prompts
        structured_suggestions = [
            {"id": "done", "command": "done", "label": "Done", "variant": "primary"},
            {"id": "create_new_listing", "command": "create new listing", "label": "Create New Listing", "variant": "secondary"}
        ]

        # Create tool message
        tool_message = ToolMessage(
            content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(structured_suggestions)} -->""",
            tool_call_id=tool_call_id,
            name="show_full_listing_details"
        )

        # Create AI message with structured data only - no additional text
        ai_message = AIMessage(
            content=f"""<!-- STRUCTURED_DATA: {json.dumps(structured_data)} -->
<!-- STRUCTURED_SUGGESTIONS: {json.dumps(structured_suggestions)} -->""",
            name="listing_agent"
        )

        return Command(update={"messages": [tool_message, ai_message]})
        
    except Exception as e:
        tool_message = ToolMessage(
            content=f"❌ Error showing listing details: {str(e)}",
            tool_call_id=tool_call_id,
            name="show_full_listing_details"
        )
        ai_message = AIMessage(
            content=f"❌ Error showing listing details: {str(e)}",
            name="listing_agent"
        )
        return Command(update={"messages": [tool_message, ai_message]})


def reconstruct_images_from_metadata(user_id: str, image_metadata: List[Dict]) -> List[Dict]:
    """
    Reconstruct full image data from lightweight metadata.
    Avoids context overflow by reading images from filesystem when needed.
    """
    import os
    import tempfile
    import base64
    
    image_files = []
    temp_dir = os.path.join(tempfile.gettempdir(), 'resellergpt_uploads', str(user_id))
    
    for metadata in image_metadata:
        filename = metadata.get('name')
        mime_type = metadata.get('mime_type', 'image/jpeg')
        file_path = os.path.join(temp_dir, filename)
        
        if os.path.exists(file_path):
            try:
                # Read file and convert to format expected by listing tools
                with open(file_path, 'rb') as f:
                    content = f.read()
                    # Convert to base64 for tools
                    base64_content = base64.b64encode(content).decode('utf-8')
                    data_url = f"data:{mime_type};base64,{base64_content}"
                    
                    image_files.append({
                        'name': filename,
                        'content': data_url,
                        'mime_type': mime_type
                    })
                    print(f"✅ DEBUG: Reconstructed image: {filename}")
            except Exception as e:
                print(f"❌ DEBUG: Failed to reconstruct {filename}: {e}")
        else:
            print(f"❌ DEBUG: Image file not found: {file_path}")
    
    return image_files


async def resolve_pm_user_id(user_session, area: str) -> Optional[str]:
    """Resolve Poshmark user ID from user session"""
    pm_user_id = None
    
    # Try marketplace_connections first
    if hasattr(user_session.user, 'marketplace_connections'):
        marketplace_connections = user_session.user.marketplace_connections or []
        for connection in marketplace_connections:
            if (hasattr(connection, 'marketplace') and 
                connection.marketplace == "poshmark" and 
                hasattr(connection, 'area') and
                connection.area == area and
                hasattr(connection, 'is_connected') and 
                connection.is_connected and
                hasattr(connection, 'marketplace_user_id') and
                connection.marketplace_user_id):
                pm_user_id = connection.marketplace_user_id
                break
    
    # Fallback to psk_accounts if needed
    if not pm_user_id and hasattr(user_session.user, 'psk_accounts'):
        psk_accounts = user_session.user.psk_accounts or []
        for account in psk_accounts:
            if hasattr(account, 'area') and account.area == area:
                pm_user_id = account.pm_user_id
                break
    
    return pm_user_id 