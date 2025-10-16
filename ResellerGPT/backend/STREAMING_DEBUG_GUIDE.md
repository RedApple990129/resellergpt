# 🔍 ResellerGPT Streaming Debug Guide

This guide will help you identify and fix the streaming issue step by step.

## 🚨 The Problem

- Frontend shows no response
- Backend makes 3 OpenAI API calls 
- Streaming doesn't work properly

## 🔧 Step-by-Step Debugging

### Step 1: Test Server Health

```bash
# Start the server
cd backend
python start_server.py

# In another terminal, test health
curl http://localhost:8000/health
```

**Expected:** `{"status": "healthy", ...}`

### Step 2: Test Authentication

```bash
# Test login with your credentials
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"devkinggod@gmail.com","password":"123456"}' \
  -c cookies.txt -v
```

**Expected:** Success response with session cookie

### Step 3: Test Agent System Directly

```bash
cd backend
python debug_streaming.py
```

This will:
- Test authentication
- Test the agent system directly
- Test all chat endpoints
- Show detailed event information

### Step 4: Test Debug Endpoint

```bash
# After login, test debug endpoint
curl -X POST http://localhost:8000/chat/debug \
  -H "Content-Type: application/json" \
  -d '{"message":"Help me list a pair of Nike sneakers","chat_history":[]}' \
  -b cookies.txt
```

**Expected:** JSON response with events and debug info

### Step 5: Test Regular Chat

```bash
# Test regular chat endpoint
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Help me list a pair of Nike sneakers","chat_history":[]}' \
  -b cookies.txt
```

**Expected:** Single response from agent

### Step 6: Test Streaming Chat

```bash
# Test streaming endpoint
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{"message":"Help me list a pair of Nike sneakers","chat_history":[]}' \
  -b cookies.txt
```

**Expected:** Multiple Server-Sent Events

## 🕵️ What to Look For

### In Server Logs

Look for these log messages:

```
🌊 Streaming chat request from user...
🚀 Starting stream generation
🔗 Connection established
📡 Yielding event 1: ping
📡 Yielding event 2: status
🎯 Starting debug processing...
📥 Event 1: <class 'dict'>
📝 Messages in event: X
```

### In Streaming Response

Should see events like:

```
data: {"type":"ping","content":"🔗 Connection established","agent_name":"system"}
data: {"type":"status","content":"🤖 ResellerGPT is processing...","agent_name":"system"}
data: {"type":"agent_start","content":"🎯 Starting agent processing...","agent_name":"listing_agent"}
data: {"type":"content","content":"Agent response...","agent_name":"listing_agent"}
data: {"type":"complete","content":"✅ Processing complete","agent_name":"listing_agent"}
```

## 🐛 Common Issues & Fixes

### Issue 1: No Events from Agent System

**Symptoms:** Debug shows 0 events, no OpenAI calls
**Fix:** 
```python
# Check if agent system is initialized properly
from main import create_multi_agent_system
app, config = create_multi_agent_system()
# Should not throw errors
```

### Issue 2: Agent System Works But No Streaming

**Symptoms:** Debug shows events, regular chat works, streaming fails
**Fix:** Check stream processing in `process_with_agent_stream()`

### Issue 3: Frontend Doesn't Receive Events

**Symptoms:** Backend logs show events, frontend gets nothing
**Fix:** 
- Check CORS headers
- Verify EventSource/fetch implementation
- Check network tab in browser

### Issue 4: Authentication Issues

**Symptoms:** 401 errors
**Fix:**
- Check session cookie
- Verify credentials
- Check middleware configuration

## 🔧 Quick Fixes

### Fix 1: Add More Logging

```python
# In process_with_agent_stream, add more logs:
logger.info(f"Processing event: {event}")
logger.info(f"Messages in event: {len(event.get('messages', []))}")
```

### Fix 2: Test Agent System Isolation

```python
# Test agent system directly:
python -c "
from main import create_multi_agent_system
app, config = create_multi_agent_system()
messages = [{'role': 'user', 'content': 'Hello'}]
for event in app.stream({'messages': messages}, config, stream_mode='values'):
    print(f'Event: {event}')
"
```

### Fix 3: Force Streaming Response

```python
# In streaming endpoint, add forced events:
async def generate_stream():
    # Force send test events first
    for i in range(3):
        yield f"data: {json.dumps({'type': 'test', 'content': f'Test event {i}'})}\n\n"
        await asyncio.sleep(0.1)
    
    # Then try agent processing...
```

## 🎯 Most Likely Issues

Based on the symptoms (3 OpenAI calls, no frontend response):

1. **Agent system works** ✅ (3 OpenAI calls confirm this)
2. **Streaming processing fails** ❌ (no events reach frontend)

### Primary Suspects:

1. **Event Processing Logic** - We're not correctly processing LangGraph events
2. **Streaming Format** - SSE format might be wrong
3. **Async Issues** - Streaming generator might not be yielding properly
4. **Frontend Integration** - Frontend might not handle SSE correctly

## 🚀 Testing Commands

Run these in order:

```bash
# 1. Test everything
cd backend && python debug_streaming.py

# 2. Test streaming directly
curl -X POST http://localhost:8000/chat/stream \
  -H "Accept: text/event-stream" \
  -d '{"message":"test"}' \
  -b cookies.txt

# 3. Check server logs
# Look for streaming-related log messages

# 4. Test with HTML client
open test_streaming_client.html
```

## 📊 Expected Results

If everything works correctly:

1. **Debug script** should show:
   - Successful authentication
   - Multiple events from agent system
   - Streaming events received

2. **Server logs** should show:
   - Event processing messages
   - Agent system activity
   - Streaming generation

3. **Frontend** should receive:
   - Connection established event
   - Status updates
   - Agent responses
   - Completion signal

## 🆘 If All Else Fails

1. **Check LangGraph Version:**
   ```bash
   pip show langgraph langgraph-swarm
   ```

2. **Test Minimal Streaming:**
   ```python
   # Create minimal streaming endpoint for testing
   @app.get("/test-stream")
   async def test_stream():
       async def generate():
           for i in range(5):
               yield f"data: {json.dumps({'test': i})}\n\n"
               await asyncio.sleep(0.5)
       return StreamingResponse(generate(), media_type="text/event-stream")
   ```

3. **Use Fallback Response:**
   ```python
   # In streaming function, always provide fallback
   if not has_yielded_content:
       yield {"type": "content", "content": "Fallback response"}
   ```

Run the debug script and share the output to identify the exact issue! 