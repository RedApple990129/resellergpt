# ResellerGPT Streaming Chat Documentation

This guide explains how to use the streaming chat endpoint for real-time interactions with the ResellerGPT agent system.

## Overview

The streaming chat endpoint (`/chat/stream`) provides real-time responses using Server-Sent Events (SSE), allowing you to see agent activity as it happens, including:

- Agent handoffs between different specialized agents
- Tool executions (image analysis, pricing research, etc.)
- Progressive response streaming
- Real-time status updates

## Endpoint Details

### `POST /chat/stream`

**Authentication:** Required (session cookie)

**Request Body:**
```json
{
  "message": "Help me list a pair of Nike sneakers",
  "chat_history": [
    {
      "role": "user",
      "content": "Previous message",
      "timestamp": "2024-01-01T12:00:00Z"
    }
  ]
}
```

**Response:** Server-Sent Events stream with `text/event-stream` content type

## Event Types

Each streaming event contains JSON data with the following structure:

```json
{
  "type": "event_type",
  "content": "Event message",
  "agent_name": "active_agent",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Event Types:

1. **`status`** - Initial processing status
   ```json
   {
     "type": "status",
     "content": "🤖 ResellerGPT is processing your request...",
     "agent_name": "system",
     "timestamp": "2024-01-01T12:00:00Z"
   }
   ```

2. **`agent_start`** - Agent processing begins
   ```json
   {
     "type": "agent_start", 
     "content": "🎯 Starting agent processing...",
     "agent_name": "listing_agent",
     "timestamp": "2024-01-01T12:00:01Z"
   }
   ```

3. **`tool`** - Tool execution status
   ```json
   {
     "type": "tool",
     "content": "👁️ Analyzing image with analyze_product_image...",
     "agent_name": "listing_agent",
     "timestamp": "2024-01-01T12:00:02Z"
   }
   ```

4. **`handoff`** - Agent handoff notification
   ```json
   {
     "type": "handoff",
     "content": "🔄 Handing off to pricing agent...",
     "agent_name": "listing_agent", 
     "timestamp": "2024-01-01T12:00:03Z"
   }
   ```

5. **`content`** - Agent response content
   ```json
   {
     "type": "content",
     "content": "I've analyzed your sneakers and created an optimized listing...",
     "agent_name": "pricing_agent",
     "timestamp": "2024-01-01T12:00:04Z"
   }
   ```

6. **`complete`** - Processing finished
   ```json
   {
     "type": "complete",
     "content": "✅ Processing complete",
     "agent_name": "pricing_agent",
     "timestamp": "2024-01-01T12:00:05Z"
   }
   ```

7. **`error`** - Error occurred
   ```json
   {
     "type": "error",
     "content": "Error message",
     "agent_name": "system",
     "timestamp": "2024-01-01T12:00:06Z"
   }
   ```

## Tool Activity Indicators

The streaming endpoint provides specific indicators for different tool types:

- **👁️ Vision Tools** - Image analysis and OCR
- **💰 Pricing Tools** - Market research and pricing analysis  
- **📦 Inventory Tools** - Inventory management operations
- **📸 Photo Tools** - Stock photo generation
- **🔄 Handoff Tools** - Agent-to-agent handoffs
- **🔧 General Tools** - Other tool executions

## Usage Examples

### JavaScript (Fetch API)

```javascript
async function streamChat(message) {
  const response = await fetch('/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'text/event-stream'
    },
    credentials: 'include',
    body: JSON.stringify({
      message: message,
      chat_history: []
    })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const eventData = JSON.parse(line.slice(6));
        console.log(`[${eventData.agent_name}] ${eventData.content}`);
        
        if (eventData.type === 'complete' || eventData.type === 'error') {
          return;
        }
      }
    }
  }
}
```

### JavaScript (EventSource - Alternative)

```javascript
// Note: EventSource doesn't support POST requests with body
// Use fetch API above for full functionality
```

### Python (httpx)

```python
import httpx
import json

async def stream_chat(message: str):
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "http://localhost:8000/chat/stream",
            json={"message": message, "chat_history": []},
            headers={"Accept": "text/event-stream"},
            cookies={"session_id": "your_session_id"}
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    event_data = json.loads(line[6:])
                    print(f"[{event_data['agent_name']}] {event_data['content']}")
                    
                    if event_data['type'] in ['complete', 'error']:
                        break
```

### cURL

```bash
# First login to get session cookie
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"your-email@example.com","password":"your-password"}' \
  -c cookies.txt

# Then stream chat
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{"message":"Help me list a pair of sneakers"}' \
  -b cookies.txt
```

## Frontend Integration

### React Hook Example

```typescript
import { useEffect, useState } from 'react';

interface StreamEvent {
  type: string;
  content: string;
  agent_name: string;
  timestamp: string;
}

export function useStreamingChat() {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);

  const sendStreamingMessage = async (message: string) => {
    setIsStreaming(true);
    setEvents([]);

    try {
      const response = await fetch('/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream'
        },
        credentials: 'include',
        body: JSON.stringify({ message, chat_history: [] })
      });

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      while (reader) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const eventData: StreamEvent = JSON.parse(line.slice(6));
            setEvents(prev => [...prev, eventData]);

            if (eventData.type === 'complete' || eventData.type === 'error') {
              setIsStreaming(false);
              return;
            }
          }
        }
      }
    } catch (error) {
      console.error('Streaming error:', error);
      setIsStreaming(false);
    }
  };

  return { events, isStreaming, sendStreamingMessage };
}
```

## Testing

### Test Scripts

1. **Python Test Script**: `python test_streaming.py`
   - Tests endpoint availability
   - Verifies authentication requirements
   - Shows example event formats

2. **HTML Test Client**: Open `test_streaming_client.html` in browser
   - Visual interface for testing
   - Real-time event display
   - Authentication integration

### Manual Testing

```bash
# Start the server
python start_server.py

# In another terminal, test streaming
python test_streaming.py

# Or open the HTML client
open test_streaming_client.html
```

## Performance Considerations

### Server-Side

- **Connection Limits**: Each streaming connection uses server resources
- **Timeout Handling**: Connections timeout after inactivity
- **Buffer Management**: Events are sent immediately to prevent buffering
- **Error Recovery**: Graceful handling of agent system errors

### Client-Side

- **Memory Management**: Clear old events to prevent memory leaks
- **Connection Monitoring**: Handle connection drops and retries
- **UI Updates**: Throttle UI updates for performance
- **Event Processing**: Process events asynchronously

### Headers for Optimal Streaming

```javascript
headers: {
  'Cache-Control': 'no-cache',
  'Connection': 'keep-alive',
  'X-Accel-Buffering': 'no'  // Disable nginx buffering
}
```

## Error Handling

### Common Errors

1. **401 Unauthorized** - Authentication required
2. **Connection Lost** - Network interruption
3. **Agent System Error** - Internal processing error
4. **Timeout** - Request processing timeout

### Error Recovery

```javascript
async function robustStreamChat(message, maxRetries = 3) {
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      await streamChat(message);
      return; // Success
    } catch (error) {
      console.log(`Attempt ${attempt} failed:`, error);
      
      if (attempt === maxRetries) {
        throw new Error(`Failed after ${maxRetries} attempts`);
      }
      
      // Wait before retry
      await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
    }
  }
}
```

## Comparison with Regular Chat

| Feature | `/chat` | `/chat/stream` |
|---------|---------|----------------|
| **Response Time** | Single response | Real-time events |
| **Agent Visibility** | Final result only | Live agent activity |
| **Tool Tracking** | Not visible | Real-time tool execution |
| **Handoffs** | Not visible | Live handoff notifications |
| **Error Handling** | Single error response | Progressive error handling |
| **Resource Usage** | Lower | Higher (persistent connection) |
| **Use Case** | Simple interactions | Complex multi-agent workflows |

## Best Practices

1. **Authentication**: Always authenticate before streaming
2. **Error Handling**: Implement robust error recovery
3. **UI Feedback**: Show streaming status to users
4. **Resource Cleanup**: Close connections properly
5. **Event Processing**: Handle all event types gracefully
6. **Connection Limits**: Limit concurrent streaming connections
7. **Timeout Management**: Set appropriate timeouts
8. **Memory Management**: Clear old events regularly

## Integration with Agent System

The streaming endpoint integrates seamlessly with the ResellerGPT swarm architecture:

- **Listing Agent** - Initial entry point for most requests
- **Stock Photo Agent** - Professional photo generation
- **Pricing Agent** - Market analysis and pricing
- **Crosslisting Agent** - Platform optimization
- **Inventory Agent** - Inventory management

Each agent can hand off to others, and all activity is streamed in real-time, providing complete visibility into the multi-agent workflow.

This enables powerful frontend experiences where users can see exactly what's happening behind the scenes as their requests are processed by the intelligent agent swarm. 