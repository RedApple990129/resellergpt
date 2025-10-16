"""
Chat API Endpoints for ResellerGPT

This module provides FastAPI endpoints for chat interactions
with the ResellerGPT multi-agent system.
"""

import asyncio
import logging
import re
from datetime import datetime
from typing import Dict, Any, Optional, List, AsyncGenerator
import json
import tempfile
import os
import uuid

from fastapi import APIRouter, HTTPException, Depends, status, Request, Response, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from api.auth_endpoints import get_current_session
from models.user import UserSession
from main import create_multi_agent_system
from tools.inventory import set_user_session_context

# Setup logging
logger = logging.getLogger(__name__)

# Create router
chat_router = APIRouter(prefix="/chat", tags=["chat"])


# Request/Response Models
class ChatMessage(BaseModel):
    """Chat message model"""
    role: str
    content: str
    timestamp: str


class UploadedImage(BaseModel):
    """Uploaded image data"""
    id: str = Field(..., description="Unique image ID")
    name: str = Field(..., description="Image filename")
    content: str = Field(..., description="Base64 data URL or file path")
    mime_type: Optional[str] = Field(None, description="MIME type")
    size: Optional[int] = Field(None, description="File size in bytes")


class ChatRequest(BaseModel):
    """Chat request model with image URL support"""
    message: str = Field(..., description="User message")
    user_id: Optional[str] = Field(None, description="User ID")
    chat_history: Optional[List[ChatMessage]] = Field(default_factory=list, description="Chat history")
    image_urls: Optional[List[str]] = Field(default_factory=list, description="Uploaded image URLs")
    conversation_id: Optional[str] = Field(default=None, description="Client-side conversation/thread ID to start a new chat within the same session")
    reset: Optional[bool] = Field(default=False, description="Force a fresh thread even within the same conversation/session")


class ChatResponse(BaseModel):
    """Chat response model"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    agent_name: Optional[str] = None
    timestamp: str
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response model"""
    status: str
    timestamp: str
    version: str


class ImageUploadResponse(BaseModel):
    """Response for image upload"""
    success: bool
    image_id: str
    url: str
    name: str
    size: int
    message: Optional[str] = None


def parse_suggestions_from_content(content: str) -> List[Dict[str, Any]]:
    """
    Parse suggestion actions from AI response content using structured approach.
    
    This function exclusively uses the STRUCTURED_SUGGESTIONS format
    which is embedded in AI responses as HTML comments.
    
    Format: <!-- STRUCTURED_SUGGESTIONS: [{"command": "done", "label": "See options", "variant": "primary"}] -->
    """
    logger.info(f"🔍 Parsing suggestions from content (length: {len(content)})")
    
    # Extract STRUCTURED suggestions (reliable approach)
    structured_pattern = r'<!-- STRUCTURED_SUGGESTIONS: (.+?) -->'
    structured_match = re.search(structured_pattern, content, re.DOTALL)
    
    if structured_match:
        try:
            structured_suggestions = json.loads(structured_match.group(1))
            logger.info(f"✅ Found STRUCTURED suggestions: {len(structured_suggestions)} items")
            logger.info(f"🎯 Structured suggestions: {[s.get('command', 'unknown') for s in structured_suggestions]}")
            return structured_suggestions
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ Failed to parse structured suggestions: {e}")
            return []
    
    # No structured suggestions found
    logger.info(f"📭 No structured suggestions found in content")
    return []


def parse_structured_data_from_content(content: str) -> Optional[Dict[str, Any]]:
    """
    Parse structured data from AI response content using embedded JSON.
    
    Format: <!-- STRUCTURED_DATA: {"type": "listing", "status": "success", "title": "...", "data": {...}} -->
    """
    logger.info(f"🔍 Parsing structured data from content")
    
    # Extract STRUCTURED data
    structured_pattern = r'<!-- STRUCTURED_DATA: (.+?) -->'
    structured_match = re.search(structured_pattern, content, re.DOTALL)
    
    if structured_match:
        try:
            structured_data = json.loads(structured_match.group(1))
            logger.info(f"✅ Found STRUCTURED data: {structured_data.get('type', 'unknown')} type")
            return structured_data
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ Failed to parse structured data: {e}")
            return None
    
    return None


# Cleaned up - backup function removed, using structured approach only

# Global app state for agents
_agent_app = None
_agent_config = None

async def get_agent_system():
    """Get or create the agent system"""
    global _agent_app, _agent_config
    if _agent_app is None or _agent_config is None:
        _agent_app, _agent_config = create_multi_agent_system()
    return _agent_app, _agent_config


async def process_with_agent_stream(
    message: str,
    user_session: UserSession,
    chat_history: Optional[List[ChatMessage]] = None,
    image_urls: Optional[List[str]] = None,
    conversation_id: Optional[str] = None,
    reset: Optional[bool] = False
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Process message with the agent system in streaming mode.
    
    Args:
        message: User message
        user_session: Current user session
        chat_history: Previous chat messages
        image_urls: URLs of uploaded images
        
    Yields:
        Streaming response chunks
    """
    try:
        logger.info(f"Starting streaming chat for user: {user_session.user.email}")
        
        # Set user session context for inventory tools
        set_user_session_context(user_session)
        
        # Yield contextual initial status based on user intent
        if any(keyword in message.lower() for keyword in ['edit', 'change', 'update', 'modify']):
            status_message = "✏️ Getting your editor ready..."
        elif any(keyword in message.lower() for keyword in ['publish', 'post', 'list']):
            status_message = "🚀 Preparing to publish..."
        elif image_urls and len(image_urls) > 0:
            status_message = "👁️ Analyzing your images..."
        else:
            status_message = "🤖 ResellerGPT is processing your request..."
        
        yield {
            "type": "status", 
            "content": status_message,
            "agent_name": "system",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Get agent system
        app, config = await get_agent_system()
        
        # Create user-specific config with thread ID scoped to session and conversation
        # This allows state persistence across a conversation but isolates after logout or new conversation
        base_thread = f"user_{user_session.user.user_id}_session_{user_session.session_id}"
        if conversation_id:
            thread_id = f"{base_thread}_conv_{conversation_id}"
        else:
            thread_id = base_thread
        if reset:
            # Append a nonce to force a fresh thread when reset is requested
            thread_id = f"{thread_id}_{uuid.uuid4().hex[:8]}"
        user_config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        

        # Important: New session should start fresh thread; nothing else to do since thread_id is session-scoped
        
        # Prepare messages for agent system
        messages = []
        
        # NOTE: When using persistent thread_id, LangGraph MemorySaver already maintains
        # the conversation history, so we don't need to add chat_history manually.
        # Adding it would cause duplicate message display.
        # 
        # For persistent threads: SKIP chat_history (MemorySaver handles it)
        # For unique threads: ADD chat_history (needed for context)
        
        # Since we're using persistent thread_id, skip adding chat_history
        # The MemorySaver will automatically provide conversation continuity
        if False:  # Disabled for persistent thread approach
            # Add chat history if provided  
            if chat_history:
                for msg in chat_history:
                    if msg.role == "user":
                        messages.append({"role": "human", "content": msg.content})
                    elif msg.role == "assistant":
                        messages.append({"role": "ai", "content": msg.content})
        
        # Process current user message with image handling
        current_message_content = message
        
        # Check if image URLs are provided for listing creation
        if image_urls and len(image_urls) > 0:
            logger.info(f"Processing {len(image_urls)} uploaded image URLs for listing creation")
            
            # Convert URLs to local file paths for processing
            image_files = []
            temp_dir = os.path.join(tempfile.gettempdir(), 'resellergpt_uploads', str(user_session.user.user_id))
            
            for url in image_urls:
                # Extract filename from URL (format: /api/images/{user_id}/{filename})
                filename = url.split('/')[-1]
                file_path = os.path.join(temp_dir, filename)
                
                if os.path.exists(file_path):
                    # Read file and convert to format expected by listing tools
                    with open(file_path, 'rb') as f:
                        content = f.read()
                        # Convert to base64 for tools
                        import base64
                        base64_content = base64.b64encode(content).decode('utf-8')
                        data_url = f"data:image/jpeg;base64,{base64_content}"
                        
                        image_files.append({
                            'name': filename,
                            'content': data_url,
                            'mime_type': 'image/jpeg'
                        })
                        pass
                else:
                    logger.warning(f"File not found: {file_path}")
            
            if image_files:
                # Store images in user session context for tools to access
                import contextvars
                from tools.listing import _user_images_context
                _user_images_context.set(image_files)

                
                # Enhance the message to indicate image upload and suggest listing creation
                if not message or len(message.strip()) < 10:
                    current_message_content = f"I've uploaded {len(image_files)} image(s). Please help me create an optimized listing for these products."
                else:
                    current_message_content = f"{message}\n\n[User uploaded {len(image_files)} image(s) for listing creation]"
                
                yield {
                    "type": "image_processing",
                    "content": f"📸 Processing {len(image_files)} uploaded images...",
                    "agent_name": "listing_agent",
                    "timestamp": datetime.utcnow().isoformat()
                }
        
        # Add current message
        messages.append({"role": "human", "content": current_message_content})
        

        
        logger.info(f"Sending {len(messages)} messages to agent system")
        
        # Yield contextual agent start notification
        is_edit_intent = any(keyword in message.lower() for keyword in ['edit', 'change', 'update', 'modify'])
        if not is_edit_intent:
            if any(keyword in message.lower() for keyword in ['publish', 'post', 'list']):
                agent_start_message = "🚀 Publishing your listing..."
            elif image_urls and len(image_urls) > 0:
                agent_start_message = "🎨 Creating your listing from images..."
            else:
                agent_start_message = "🎯 Getting things ready..."
            
            yield {
                "type": "agent_start", 
                "content": agent_start_message,
                "agent_name": "listing_agent",
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Process through agent system with proper streaming
        # Strategy: Find current user message in stream, only process responses after it
        current_user_message = current_message_content
        found_current_message_index = None
        last_processed_count = 0  # Track processed messages within current request
        current_agent = "listing_agent"
        has_yielded_content = False
        accumulated_content = ""  # Track all content for final suggestion parsing
        
        try:
            logger.info("Starting LangGraph streaming...")
            
            # Stream through the agent system - this should work like the original main.py
            for event in app.stream(
                {"messages": messages},
                user_config,
                stream_mode="values"
            ):
                logger.debug(f"Received event: {type(event)}")
                print("🎮 DEBUG: Received event type:", type(event), "keys:", list(event.keys()) if isinstance(event, dict) else "N/A")
                
                if "messages" in event:
                    current_messages = event["messages"]
                    
                    logger.debug(f"Current messages count: {len(current_messages)}")
                    
                    # Find current user message if not found yet
                    if found_current_message_index is None:
                        for i, msg in enumerate(current_messages):
                            if (hasattr(msg, 'type') and msg.type == "human" and 
                                hasattr(msg, 'content') and current_user_message in str(msg.content)):
                                found_current_message_index = i
                                break
                        
                        # If we still haven't found it, assume it's the last human message
                        if found_current_message_index is None:
                            for i in range(len(current_messages) - 1, -1, -1):
                                if hasattr(current_messages[i], 'type') and current_messages[i].type == "human":
                                    found_current_message_index = i
                                    break
                    
                    # Only process messages that come AFTER the current user message
                    # AND that we haven't processed in previous events
                    new_messages = []
                    if found_current_message_index is not None:
                        response_start_index = found_current_message_index + 1
                        all_responses = current_messages[response_start_index:]
                        
                        # Only process responses we haven't seen yet
                        new_messages = all_responses[last_processed_count:]
                        # Update count for next event
                        last_processed_count = len(all_responses)
                    else:
                        new_messages = []
                    
                    for new_msg in new_messages:
                        logger.debug(f"Processing new message: {type(new_msg)}, has type: {hasattr(new_msg, 'type')}")
                        
                        if hasattr(new_msg, 'type'):
                            if new_msg.type == "ai":
                                # Normalize AI message content to string
                                raw_content = getattr(new_msg, 'content', '')
                                try:
                                    if isinstance(raw_content, list):
                                        # LangChain content parts
                                        parts = []
                                        for p in raw_content:
                                            if isinstance(p, dict):
                                                if 'text' in p:
                                                    parts.append(str(p['text']))
                                                elif 'content' in p:
                                                    parts.append(str(p['content']))
                                            else:
                                                parts.append(str(p))
                                        content = "\n".join([c for c in parts if c])
                                    elif isinstance(raw_content, dict):
                                        content = str(raw_content.get('text') or raw_content.get('content') or '')
                                    else:
                                        content = str(raw_content)
                                except Exception:
                                    content = str(raw_content)
                                
                                print("🤖 DEBUG: AI message content:", content[:100] + "..." if len(content) > 100 else content)
                                # AI agent response
                                agent_name = getattr(new_msg, 'name', 'agent')
                                current_agent = agent_name
                                
                                logger.info(f"AI response from {agent_name}: {content[:100]}...")
                                
                                # Check for handoff indicators
                                if isinstance(content, str) and any(keyword in content.lower() for keyword in ['handoff', 'transferring', 'handing off']):
                                    yield {
                                        "type": "handoff",
                                        "content": f"🔄 {content}",
                                        "agent_name": agent_name,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                else:
                                    # Regular agent response
                                    if content:
                                        # Accumulate content for final suggestion parsing
                                        accumulated_content += content + "\n\n"
                                        logger.info(f"🎯 AI message content accumulated for suggestions (length: {len(accumulated_content)})")
                                        
                                        yield {
                                            "type": "content",
                                            "content": content,
                                            "agent_name": agent_name,
                                            "timestamp": datetime.utcnow().isoformat()
                                        }
                                        has_yielded_content = True
                                
                            elif new_msg.type == "tool":
                                # Tool execution
                                tool_name = getattr(new_msg, 'name', 'unknown_tool')
                                tool_content = getattr(new_msg, 'content', '')
                                

                                logger.info(f"Tool execution: {tool_name}")
                                
                                # CRITICAL: Only accumulate content from tools that return user-facing STRINGS
                                # Most tools return Commands with ToolMessage(JSON) + AIMessage(user text)
                                # - ToolMessage content = JSON, should NOT be accumulated or displayed  
                                # - AIMessage content = gets accumulated separately when AI message is processed
                                # ONLY these tools return STRINGs directly for users (not Commands):
                                if tool_name in ["parse_and_update_draft", "show_staged_updates", "show_full_listing_details"]:
                                    logger.info(f"🎯 Accumulating STRING content from {tool_name} (length: {len(str(tool_content))})")
                                    if tool_content:
                                        accumulated_content += str(tool_content) + "\n\n"
                                        logger.info(f"🎯 String tool content accumulated. Total length: {len(accumulated_content)}")
                                        
                                        # This tool returns a string meant for direct user display
                                        yield {
                                            "type": "content",
                                            "content": str(tool_content),
                                            "agent_name": current_agent,
                                            "timestamp": datetime.utcnow().isoformat()
                                        }
                                        has_yielded_content = True
                                
                                # Show different messages for different tool types
                                if "handoff" in tool_name.lower():
                                    target_agent = tool_name.replace('handoff_to_', '').replace('_agent', '')
                                    # More natural handoff messages based on target agent
                                    if target_agent == "crosslisting":
                                        handoff_message = "✏️ Connecting you with our editing specialist..."
                                    else:
                                        handoff_message = f"🔄 Connecting with {target_agent} specialist..."
                                    
                                    yield {
                                        "type": "tool",
                                        "content": handoff_message,
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                elif "vision" in tool_name.lower() or "image" in tool_name.lower():
                                    yield {
                                        "type": "tool",
                                        "content": f"👁️ Analyzing image with {tool_name}...",
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                elif "price" in tool_name.lower() or "market" in tool_name.lower():
                                    yield {
                                        "type": "tool",
                                        "content": f"💰 Researching pricing with {tool_name}...",
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                elif "inventory" in tool_name.lower():
                                    yield {
                                        "type": "tool",
                                        "content": f"📦 Checking inventory with {tool_name}...",
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                elif "photo" in tool_name.lower():
                                    yield {
                                        "type": "tool",
                                        "content": f"📸 Working on photos with {tool_name}...",
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                                elif tool_name in ["edit_listing_draft", "show_current_draft", "update_draft_field", "finish_editing", "parse_and_update_draft"]:
                                    # Don't show generic tool messages for editing tools
                                    # The actual AI messages from these tools are the user-facing content
                                    pass
                                else:
                                    yield {
                                        "type": "tool",
                                        "content": f"🔧 Using {tool_name}...",
                                        "agent_name": current_agent,
                                        "timestamp": datetime.utcnow().isoformat()
                                    }
                            
                            elif new_msg.type == "human":
                                # Skip human messages (already processed)
                                continue
                    
                    # Update message count
                    last_message_count = len(current_messages)
                
                # Add small delay to allow UI processing
                await asyncio.sleep(0.05)
            
        except Exception as e:
            logger.error(f"Exception in agent system: {e}")
            import traceback
            traceback.print_exc()
            logger.error(f"Error in agent system streaming: {str(e)}")
            yield {
                "type": "error",
                "content": f"Error in agent processing: {str(e)}",
                "agent_name": current_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # If no content was yielded, provide a default response
        if not has_yielded_content:
            logger.warning("No content was yielded from agent system, providing fallback")
            fallback_content = "I understand you'd like help with reselling. You can upload a photo of an item and I'll help create optimized listings, suggest pricing, generate professional photos, and optimize for different platforms. What would you like to work on today?"
            accumulated_content = fallback_content
            yield {
                "type": "content",
                "content": fallback_content,
                "agent_name": current_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Parse suggestions from accumulated content and send final update
        if accumulated_content.strip():
            logger.info(f"🎯 Parsing suggestions from accumulated content (length: {len(accumulated_content)})")
            logger.info(f"🎯 Content sample: {repr(accumulated_content[:300])}")
            logger.info(f"🎯 Content tail: {repr(accumulated_content[-500:])}")
            logger.info(f"🎯 Full accumulated content: {repr(accumulated_content)}")
            suggestions = parse_suggestions_from_content(accumulated_content)
            structured_data = parse_structured_data_from_content(accumulated_content)
            
            # Always send suggestions chunk even if empty to ensure consistent behavior
            logger.info(f"🎯 Final parsing: Found {len(suggestions)} suggestions: {[s['command'] for s in suggestions] if suggestions else 'none'}")
            logger.info(f"🎯 Final parsing: Found structured data: {structured_data.get('type') if structured_data else 'none'}")
            
            # Remove suggestion sections and structured data from accumulated content
            clean_content = accumulated_content
            patterns_to_remove = [
                # STRUCTURED suggestions marker (remove from display)
                r'<!-- STRUCTURED_SUGGESTIONS: .+? -->',
                # STRUCTURED data marker (remove from display)
                r'<!-- STRUCTURED_DATA: .+? -->',
            ]
            
            for pattern in patterns_to_remove:
                clean_content = re.sub(pattern, '', clean_content, flags=re.MULTILINE)
            
            # Clean up extra whitespace and separators
            clean_content = re.sub(r'\n---\n\s*\n', '\n\n', clean_content)
            clean_content = re.sub(r'\n{3,}', '\n\n', clean_content).strip()
            
            # For crosslisting agent, suppress content when structured data is present
            # This prevents raw text from showing alongside structured cards
            if current_agent == "crosslisting_agent" and structured_data:
                logger.info(f"🎯 Suppressing raw content for crosslisting_agent with structured data type: {structured_data.get('type')}")
                clean_content = ""
            
            # Send final update with clean content, suggestions, and structured data
            yield {
                "type": "suggestions",
                "content": clean_content,
                "suggestions": suggestions,
                "structured_data": structured_data,
                "agent_name": current_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Send completion signal
        yield {
            "type": "complete",
            "content": "✅ Processing complete",
            "agent_name": current_agent,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in streaming processing: {str(e)}")
        yield {
            "type": "error",
            "content": f"Streaming failed: {str(e)}",
            "agent_name": "system",
            "timestamp": datetime.utcnow().isoformat()
        }


@chat_router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    user_session: UserSession = Depends(get_current_session)
):
    """
    Streaming chat endpoint for ResellerGPT conversation.
    
    Args:
        request: Chat request with message and history
        user_session: Current user session
        
    Returns:
        Streaming response with Server-Sent Events
    """
    logger.info(f"🌊 Streaming chat request from user {user_session.user.user_id}: {request.message[:100]}...")
    
    async def generate_stream() -> AsyncGenerator[str, None]:
        try:
            logger.info("🚀 Starting stream generation")
            
            # Send initial ping to test connection
            initial_event = {
                "type": "ping",
                "content": "🔗 Connection established",
                "agent_name": "system",
                "timestamp": datetime.utcnow().isoformat()
            }
            yield f"data: {json.dumps(initial_event)}\n\n"
            
            # Process with agent in streaming mode
            event_count = 0
            async for chunk in process_with_agent_stream(
                message=request.message,
                user_session=user_session,
                chat_history=request.chat_history,
                image_urls=request.image_urls,
                conversation_id=request.conversation_id,
                reset=request.reset
            ):
                event_count += 1
                logger.debug(f"📡 Yielding event {event_count}: {chunk.get('type', 'unknown')}")
                
                # Format as Server-Sent Event
                yield f"data: {json.dumps(chunk)}\n\n"
            
            logger.info(f"✅ Stream completed with {event_count} events")
            
        except Exception as e:
            logger.error(f"❌ Error in streaming chat endpoint: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # Send error in SSE format
            error_chunk = {
                "type": "error",
                "content": f"Chat processing failed: {str(e)}",
                "agent_name": "system",
                "timestamp": datetime.utcnow().isoformat()
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
            "Access-Control-Allow-Origin": "*",  # For testing - adjust in production
            "Access-Control-Allow-Headers": "*",
        }
    )


@chat_router.post("/debug")
async def chat_debug(
    request: ChatRequest,
    user_session: UserSession = Depends(get_current_session)
):
    """
    Debug endpoint to test agent system directly.
    
    Args:
        request: Chat request with message and history
        user_session: Current user session
        
    Returns:
        Debug information about agent processing
    """
    logger.info(f"🔍 Debug chat request from user {user_session.user.user_id}: {request.message[:100]}...")
    
    try:
        # Set user session context for inventory tools
        set_user_session_context(user_session)
        
        # Get agent system
        app, config = await get_agent_system()
        
        # Create user-specific config
        user_config = {
            "configurable": {
                "thread_id": f"debug_{user_session.user.user_id}_session_{user_session.session_id}"
            }
        }
        
        # Prepare messages
        messages = [{"role": "user", "content": request.message}]
        
        logger.info(f"🎯 Starting debug processing with {len(messages)} messages")
        
        # Process through agent system and collect all events
        events = []
        event_count = 0
        
        for event in app.stream(
            {"messages": messages},
            user_config,
            stream_mode="values"
        ):
            event_count += 1
            logger.info(f"📥 Event {event_count}: {type(event)}")
            
            if "messages" in event:
                current_messages = event["messages"]
                logger.info(f"📝 Messages in event: {len(current_messages)}")
                
                for i, msg in enumerate(current_messages):
                    msg_info = {
                        "index": i,
                        "type": getattr(msg, 'type', 'unknown'),
                        "name": getattr(msg, 'name', None),
                        "content_preview": str(msg.content)[:100] if hasattr(msg, 'content') else "No content"
                    }
                    logger.info(f"  📄 Message {i}: {msg_info}")
                    events.append(msg_info)
        
        logger.info(f"✅ Debug processing completed with {event_count} events")
        
        return {
            "success": True,
            "message": f"Debug completed with {event_count} events",
            "user_id": user_session.user.user_id,
            "total_events": event_count,
            "events": events,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Debug endpoint error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            "success": False,
            "message": f"Debug failed: {str(e)}",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


@chat_router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status response
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0"
    )


@chat_router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_session: UserSession = Depends(get_current_session)
):
    """
    Process chat message through the ResellerGPT agent system.
    
    Args:
        request: Chat request with message and history
        user_session: Current user session
        
    Returns:
        Chat response from the agent system
    """
    try:
        logger.info(f"Processing chat message for user: {user_session.user.email}")
        logger.debug(f"Message: {request.message}")
        
        # Set user session context for inventory tools
        set_user_session_context(user_session)
        
        # Get agent system
        app, config = await get_agent_system()
        
        # Create user-specific config with thread ID scoped to session and conversation
        base_thread = f"user_{user_session.user.user_id}_session_{user_session.session_id}"
        if request.conversation_id:
            thread_id = f"{base_thread}_conv_{request.conversation_id}"
        else:
            thread_id = base_thread
        if request.reset:
            thread_id = f"{thread_id}_{uuid.uuid4().hex[:8]}"
        user_config = {
            "configurable": {
                "thread_id": thread_id
            }
        }
        
        # Prepare message for agent system
        messages = [{"role": "user", "content": request.message}]
        
        # Add chat history if provided
        if request.chat_history:
            history_messages = []
            for msg in request.chat_history:
                history_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            messages = history_messages + messages
        
        logger.info("Sending message to agent system")
        
        # Process through agent system
        result_messages = []
        agent_name = "listing_agent"  # Default starting agent
        
        try:
            # Stream through the agent system
            for event in app.stream(
                {"messages": messages},
                user_config,
                stream_mode="values"
            ):
                if "messages" in event:
                    current_messages = event["messages"]
                    
                    # Get the last AI message
                    for message in reversed(current_messages):
                        if hasattr(message, 'type') and message.type == "ai":
                            result_messages.append(message.content)
                            if hasattr(message, 'name'):
                                agent_name = message.name
                            break
        
        except Exception as e:
            logger.error(f"Error in agent system: {str(e)}")
            # Return a fallback response
            result_messages = [
                "I'm sorry, I encountered an issue processing your request. "
                "Please try again or contact support if the problem persists."
            ]
        
        # Prepare response
        response_message = result_messages[-1] if result_messages else (
            "I understand you'd like help with reselling. "
            "You can upload a photo of an item and I'll help create optimized listings, "
            "suggest pricing, generate professional photos, and optimize for different platforms. "
            "What would you like to work on today?"
        )
        
        return ChatResponse(
            success=True,
            message=response_message,
            agent_name=agent_name,
            timestamp=datetime.utcnow().isoformat(),
            data={
                "user_id": user_session.user.user_id,
                "total_messages": len(result_messages)
            }
        )
        
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "An error occurred while processing your message",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


@chat_router.get("/")
async def root():
    """
    Root endpoint.
    
    Returns:
        Welcome message
    """
    return {
        "message": "Welcome to ResellerGPT API",
        "version": "1.0.0",
        "docs": "/docs"
    } 


@chat_router.post("/upload-images", response_model=List[ImageUploadResponse])
async def upload_images_immediately(
    files: List[UploadFile] = File(...),
    user_session: UserSession = Depends(get_current_session)
):
    """
    Upload images immediately when user selects them.
    Returns URLs that can be used later in chat messages.
    
    Args:
        files: List of uploaded image files
        user_session: Current user session
        
    Returns:
        List of upload responses with URLs
    """
    try:
        logger.info(f"Uploading {len(files)} images for user {user_session.user.email}")
        
        uploaded_images = []
        
        for file in files:
            # Validate file type
            if not file.content_type or not file.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail=f"File {file.filename} is not an image")
            
            # Generate unique filename
            file_extension = os.path.splitext(file.filename or 'image.jpg')[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Create temporary directory for user
            temp_dir = os.path.join(tempfile.gettempdir(), 'resellergpt_uploads', str(user_session.user.user_id))
            os.makedirs(temp_dir, exist_ok=True)
            
            # Save file temporarily
            file_path = os.path.join(temp_dir, unique_filename)
            
            content = await file.read()
            with open(file_path, 'wb') as f:
                f.write(content)
            
            # Generate image ID and URL
            image_id = str(uuid.uuid4())
            # Use relative path that can be served by the backend
            image_url = f"/chat/images/{user_session.user.user_id}/{unique_filename}"
            
            uploaded_images.append(ImageUploadResponse(
                success=True,
                image_id=image_id,
                url=image_url,
                name=file.filename or unique_filename,
                size=len(content)
            ))
            
            logger.info(f"Uploaded image: {file.filename} -> {image_url}")
        
        return uploaded_images
        
    except Exception as e:
        logger.error(f"Error uploading images: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@chat_router.get("/images/{user_id}/{filename}")
async def serve_uploaded_image(
    user_id: str,
    filename: str,
    user_session: UserSession = Depends(get_current_session)
):
    """
    Serve uploaded images for the authenticated user.
    
    Args:
        user_id: User ID from URL
        filename: Image filename
        user_session: Current user session for auth
        
    Returns:
        File response with the image
    """
    try:
        # Security check: users can only access their own images
        if user_session.user.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Construct file path
        temp_dir = os.path.join(tempfile.gettempdir(), 'resellergpt_uploads', str(user_id))
        file_path = os.path.join(temp_dir, filename)
        
        # Check if file exists
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Serve the file
        from fastapi.responses import FileResponse
        return FileResponse(
            path=file_path,
            media_type='image/jpeg',  # Default, could be detected
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving image: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to serve image") 