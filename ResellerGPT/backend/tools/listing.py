"""
Listing tools for ResellerGPT - Refactored to use API client for better separation of concerns.
"""

import asyncio
import contextvars
import uuid
from typing import Dict, List, Optional
from api.crosslisting_api_client import CrosslistingAPIClient
from tools.inventory import get_user_session_context

# Context variable to store uploaded images from frontend
_user_images_context: contextvars.ContextVar[Optional[List[Dict]]] = contextvars.ContextVar('user_images', default=None)

def get_uploaded_images() -> Optional[List[Dict]]:
    """Get images uploaded by the user from frontend"""
    images = _user_images_context.get()
    print("📸 DEBUG: get_uploaded_images returning", len(images) if images else 0, "images")
    return images

def set_uploaded_images(images: List[Dict]) -> None:
    """Set images uploaded by the user"""
    _user_images_context.set(images)

def generate_inventory_id() -> str:
    """Generate a unique inventory ID for the listing"""
    return str(uuid.uuid4())[:8]


def create_listing_for_product(platform: str = "Poshmark", area: str = "us", pm_user_id: str = None) -> Dict:
    """
    Main entry point for creating a listing from uploaded images.
    Implements the complete crosslisting workflow using API client.
    
    Args:
        platform (str): Target platform (default: "Poshmark")
        area (str): Area code (default: "us")
        pm_user_id (str): Poshmark user ID (required for Poshmark)
        
    Returns:
        Dict: Complete listing creation results
    """
    try:
        print(f"🚀 DEBUG: create_listing_for_product called with platform={platform}, area={area}")
        
        # Get uploaded images from context
        image_files = get_uploaded_images()
        if not image_files:
            return {
                "status": "error", 
                "error": "No images found. Please upload images first."
            }
        
        print(f"📸 DEBUG: Found {len(image_files)} uploaded images")
        
        if platform.lower() == "poshmark" and not pm_user_id:
            # Try to get pm_user_id from user session
            user_session = get_user_session_context()
            print("*"*50, "\n", user_session)
            if user_session:
                print(f"🔍 DEBUG: Looking for Poshmark connection for area '{area}'")
                
                # PRIORITY 1: Try marketplace_connections first (more current)
                if hasattr(user_session.user, 'marketplace_connections'):
                    marketplace_connections = user_session.user.marketplace_connections or []
                    print(f"🔍 DEBUG: Found {len(marketplace_connections)} marketplace connections")
                    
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
                            print(f"✅ DEBUG: Found pm_user_id from marketplace_connections: {pm_user_id} for area: {area}")
                            break
                
                # PRIORITY 2: Fallback to psk_accounts (legacy) only if marketplace_connections failed
                if not pm_user_id and hasattr(user_session.user, 'psk_accounts'):
                    psk_accounts = user_session.user.psk_accounts or []
                    print(f"🔍 DEBUG: Fallback to {len(psk_accounts)} PSK accounts (legacy)")
                    for account in psk_accounts:
                        if hasattr(account, 'area') and account.area == area:
                            pm_user_id = account.pm_user_id
                            print(f"⚠️ DEBUG: Using legacy pm_user_id from PSK accounts: {pm_user_id} (may be outdated)")
                            break
            
            if not pm_user_id:
                return {
                    "status": "error", 
                    "error": f"No Poshmark user ID found for area '{area}'. Please link your Poshmark account first."
                }
        
        # Run the complete workflow
        result = asyncio.run(create_complete_listing_workflow(image_files, platform, area, pm_user_id))
        return result
        
    except Exception as e:
        print(f"🚨 DEBUG: Exception in create_listing_for_product: {str(e)}")
        return {"status": "error", "error": str(e)}


async def create_complete_listing_workflow(image_files: List[Dict], platform: str, area: str, pm_user_id: str) -> Dict:
    """
    Complete listing workflow using the API client.
    """
    try:
        user_session = get_user_session_context()
        if not user_session:
            return {"status": "error", "error": "User session not found"}

        user_id = str(user_session.user.user_id)
        inventory_id = generate_inventory_id()
        market = f"{platform}_{area}"
        
        print(f"🔄 DEBUG: Starting complete listing workflow for {market}")
        print(f"🔍 DEBUG: Platform check: '{platform}' -> '{platform.lower()}' == 'poshmark' = {platform.lower() == 'poshmark'}")
        
        # Initialize API client
        api_client = CrosslistingAPIClient()
        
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
        print(f"🔍 DEBUG: Uploaded file paths: {images_uploaded}")
        
        # Step 3a: Generate basic details from image (first call)
        print("🤖 Step 3a: Generating basic details from images...")
        details_result = await api_client.generate_details_from_image(
            user_id, images_uploaded, market, condition="New With Tags / Box", inventory_id=inventory_id
        )
        if not details_result["success"]:
            # Clean up on error
            await api_client.delete_images_for_smart_filling(user_id, parent_dir)
            return {"status": "error", "error": details_result.get("error")}
        
        generated_details = details_result.get("data", {})
        print(f"✅ Basic details generated: {generated_details.get('title', 'No title')}")
        
        # Step 3b: Generate category and size information (second call)
        print("🤖 Step 3b: Generating category and size information...")
        # Format market for second call (capitalize platform name)
        formatted_market = f"{platform.title()}_{area}"  # e.g. "Poshmark_us"
        category_result = await api_client.generate_category_from_image(
            user_id, images_uploaded, formatted_market, condition="New With Tags / Box", inventory_id=inventory_id
        )
        if not category_result["success"]:
            # Clean up on error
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
            # Convert price to cents (API expects price in cents)
            price_amount = int(generated_details.get("resale_price", 25) * 100)
            discount_result = await api_client.get_poshmark_discount(user_id, pm_user_id, price_amount, post_id)
            if discount_result["success"]:
                discount_data = discount_result.get("data", [])
                presentation = discount_result.get("presentation", {})
                print(f"✅ Discount options: {len(discount_data)} available")
                print(f"✅ Shipping info: {presentation.get('shipping_discount_display_info', {}).get('label', 'N/A')}")
        
        # Step 5: Clean up temporary analysis files
        print("🧹 Step 5: Cleaning up temporary files...")
        await api_client.delete_images_for_smart_filling(user_id, parent_dir)
        
        # Step 6: Check publish availability
        print("🔍 Step 6: Checking publish availability...")
        formatted_market = f"{platform.title()}_{area}"  # e.g. "Poshmark_us"
        availability_result = await api_client.check_publish_availability(user_id, formatted_market)
        
        if not availability_result.get("success", False):
            return {
                "status": "error", 
                "error": f"Publishing not available for {formatted_market}"
            }
        
        print(f"✅ Publishing available for {formatted_market}")
        
        # Step 7: Save inventory
        print("💾 Step 7: Saving inventory...")
        listing_data = {
            "title": generated_details.get("title", ""),
            "description": generated_details.get("description", ""),
            "brand": generated_details.get("brand", ""),
            "condition": 1,
            "primary_color": generated_details.get("primary_color", ""),
            "secondary_color": generated_details.get("secondary_color", ""),
            "resale_price": generated_details.get("resale_price", 25),
            "original_price": generated_details.get("original_price", 50),
            "asset_names": [image_path.split("/")[-1] for image_path in images_uploaded],  # Extract filenames from uploaded paths
            "incomplete_markets": [market],
            "platform": platform,
            "area": area,
            # Include category and size information from second API call
            "category": generated_details.get("category", {}),
            "size": generated_details.get("size", {}),
            # Include discount information for Poshmark
            "discount_data": discount_data,
            "shipping_presentation": discount_data and len(discount_data) > 0
        }
        
        print(f"🔍 DEBUG: Asset names for save_inventory: {listing_data['asset_names']}")
        save_result = await api_client.save_inventory(user_id, listing_data, inventory_id)
        if not save_result["success"]:
            return {"status": "error", "error": save_result.get("error")}
        
        listing_id = save_result.get("listing_id", inventory_id)
        print(f"✅ Inventory saved with ID: {listing_id}")
        
        # Step 8: Upload assets to S3
        print("☁️ Step 8: Uploading assets to S3...")
        s3_result = await api_client.upload_assets_to_s3(user_id, listing_id, listing_data["asset_names"], image_files)
        if not s3_result["success"]:
            return {"status": "error", "error": s3_result.get("error")}
        
        # Extract S3 keys from upload result - handle real API format
        # Real format: data = [ [{"key": "..."}, {"key": "..._thumb"}, {...}], [...] ]
        s3_data = s3_result.get("data", [])
        s3_keys = []
        
        if not s3_data:
            print("⚠️  No S3 data returned from upload")
        else:
            print(f"🔍 Processing S3 upload data: {len(s3_data)} result(s)")
            
            for i, result_item in enumerate(s3_data):
                if isinstance(result_item, list):
                    # Real API format: each item is an array of key objects
                    print(f"  📁 Processing image {i}: {len(result_item)} key objects")
                    for j, key_obj in enumerate(result_item):
                        if isinstance(key_obj, dict) and "key" in key_obj:
                            key_value = key_obj["key"]
                            # Only collect actual S3 keys (not signed URLs)
                            if key_value and not key_value.startswith("http"):
                                s3_keys.append(key_value)
                                print(f"    ✅ S3 key {j}: {key_value}")
                            else:
                                print(f"    ⏭️  Skipping signed URL {j}: {key_value[:50]}...")
                elif isinstance(result_item, dict) and "key" in result_item:
                    # Fallback: direct key object
                    key_value = result_item["key"]
                    if key_value and not key_value.startswith("http"):
                        s3_keys.append(key_value)
                        print(f"  ✅ Direct S3 key: {key_value}")
                else:
                    print(f"  ⚠️  Unexpected result format at index {i}: {type(result_item)}")
        
        print(f"✅ Assets uploaded to S3: {s3_keys}")

        # Filter out thumbnail keys for publishing to avoid duplicate blurred images
        image_s3_keys = [key for key in s3_keys if "thumb" not in key]
        print(f"🧹 Filtered S3 keys for publishing (no thumbs): {image_s3_keys}")
        
        # Step 9: Save Poshmark inventory (if Poshmark)
        if platform.lower() == "poshmark":
            print("🔖 Step 9: Saving Poshmark inventory...")
            pm_save_result = await api_client.save_poshmark_inventory(user_id, listing_id, pm_user_id, area, listing_data)
            if not pm_save_result["success"]:
                return {"status": "error", "error": pm_save_result.get("error")}
            print(f"✅ Poshmark inventory saved")
            
            # Step 10: Add publish log
            print("📝 Step 10: Adding publish log...")
            # Use the first S3 key from upload result (prefer thumb version if available)
            if not s3_keys:
                return {"status": "error", "error": "No S3 keys available for publish log"}
            
            # Look for thumb version first, otherwise use the first available key
            thumb_keys = [key for key in s3_keys if "thumb" in key]
            publish_s3_key = thumb_keys[0] if thumb_keys else s3_keys[0]
            
            target_markets = [formatted_market]  # e.g., ["Poshmark_us"]
            print(f"🔑 Using S3 key for publish log: {publish_s3_key}")
            log_result = await api_client.add_publish_log(
                user_id, 
                listing_id, 
                publish_s3_key, 
                listing_data.get("title", ""), 
                target_markets, 
                "add"
            )
            if not log_result["success"]:
                return {"status": "error", "error": log_result.get("error")}
            print(f"✅ Publish log added")
            
            # Step 11: Download assets
            print("⬇️ Step 11: Downloading assets...")
            # Use only original image S3 keys (exclude thumbs)
            if not image_s3_keys:
                print("⚠️  No S3 keys available, skipping download step")
                download_result = {"success": True, "data": []}
            else:
                download_result = await api_client.download_assets(user_id, listing_id, image_s3_keys)
            if not download_result["success"]:
                return {"status": "error", "error": download_result.get("error")}
            downloaded_files = download_result.get("data", [])
            print(f"✅ Assets downloaded: {downloaded_files}")
            
            # Step 12: Publish on Poshmark
            print("🚀 Step 12: Publishing on Poshmark...")
            publish_result = await api_client.publish_inventory_on_poshmark(
                user_id, 
                listing_id, 
                pm_user_id, 
                post_id, 
                xsrf_token, 
                listing_data, 
                downloaded_files, 
                area
            )
            if not publish_result["success"]:
                return {"status": "error", "error": publish_result.get("error")}
            published_post_id = publish_result.get("data", post_id)
            print(f"✅ Published on Poshmark - Post ID: {published_post_id}")
            
            # Step 13: Delete inventory asset directory
            print("🗑️ Step 13: Cleaning up asset directory...")
            cleanup_result = await api_client.delete_inventory_asset_dir(user_id, listing_id)
            if not cleanup_result["success"]:
                return {"status": "error", "error": cleanup_result.get("error")}
            print(f"✅ Asset directory cleaned up")
            
            # Step 14: Update publish log
            print("✅ Step 14: Updating publish log...")
            # Mark the target market as successfully published
            success_markets = [formatted_market]  # e.g., ["Poshmark_us"] 
            target_markets = [formatted_market]   # e.g., ["Poshmark_us"]
            update_result = await api_client.update_publish_log(user_id, listing_id, success_markets, target_markets)
            if not update_result["success"]:
                return {"status": "error", "error": update_result.get("error")}
            print(f"✅ Publish log updated for markets: {success_markets}")
        
        # Return success result
        return {
            "status": "success",
            "message": f"✅ Created optimized {platform} listing!",
            "listing": {
                "id": listing_id,
                "title": listing_data["title"],
                "description": listing_data["description"][:100] + "..." if len(listing_data["description"]) > 100 else listing_data["description"],
                "brand": listing_data["brand"],
                "price": listing_data["resale_price"],
                "platform": platform,
                "area": area,
                "status": "draft"
            },
            "workflow_steps": [
                "✅ Draft created",
                "✅ Images uploaded",
                "✅ Basic details generated",
                "✅ Category & size generated",
                "✅ Discount retrieved" if platform.lower() == "poshmark" else "⏭️ Discount (N/A)",
                "✅ Publish availability checked",
                "✅ Inventory saved",
                "✅ Assets uploaded",
                "✅ Platform data saved",
                "✅ Publish log added" if platform.lower() == "poshmark" else "⏭️ Publish log (N/A)",
                "✅ Assets downloaded" if platform.lower() == "poshmark" else "⏭️ Assets download (N/A)",
                "✅ Published on platform" if platform.lower() == "poshmark" else "⏭️ Platform publish (N/A)",
                "✅ Asset cleanup" if platform.lower() == "poshmark" else "⏭️ Asset cleanup (N/A)",
                "✅ Publish log updated" if platform.lower() == "poshmark" else "⏭️ Log update (N/A)"
            ],
            "display_instruction": "Show the listing details in a structured format with title, description, price, and platform information."
        }
        
    except Exception as e:
        print(f"🚨 DEBUG: Exception in create_complete_listing_workflow: {str(e)}")
        return {"status": "error", "error": str(e)}


# Backward compatibility functions (kept for existing imports)
def create_listing_from_uploaded_images(platform: str = "Poshmark") -> Dict:
    """Backward compatibility wrapper"""
    return create_listing_for_product(platform)

def create_listing_from_images_optimized(image_files: List[Dict] = None, platform: str = "Poshmark", user_notes: str = "") -> Dict:
    """Legacy function - redirects to main workflow"""
    if image_files:
        set_uploaded_images(image_files)
    return create_listing_for_product(platform)
