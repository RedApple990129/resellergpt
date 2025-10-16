# ResellerGPT - Multi-Agent Reselling System

A sophisticated multi-agent AI system built with LangGraph for intelligent reselling automation. Upload a photo, get optimized listings across multiple platforms with pricing insights and professional stock photos.

## Project Structure

```
resellergpt/
├── agents/                     # Specialized AI agents (Swarm Architecture)
│   ├── __init__.py
│   ├── listing_agent.py           # Main entry point + photo → listing conversion
│   ├── stock_photo_agent.py       # Professional photo generation
│   ├── pricing_agent.py           # Market analysis & pricing
│   ├── crosslisting_agent.py      # Platform optimization
│   └── inventory_agent.py         # Inventory management & UI
├── tools/                     # Tool functions
│   ├── __init__.py
│   ├── vision.py             # Image analysis & OCR
│   ├── listing.py            # Content generation
│   ├── stock_photos.py       # Photo generation tools
│   ├── pricing.py            # Market data & pricing
│   ├── crosslisting.py       # Platform adaptation
│   ├── inventory.py          # Inventory management
│   └── conversation.py       # Chat interface tools
├── config/                    # Configuration settings
│   ├── __init__.py
│   ├── settings.py           # Environment and model settings
│   └── prompts.py            # Agent prompts and instructions
├── utils/                     # Utility functions
│   ├── __init__.py
│   └── helpers.py            # Helper functions
├── main.py                   # Main entry point
├── requirements.txt          # Dependencies
└── README.md                 # This file
```

## Features - Tier 1 MVP

### Core Agents (Swarm Architecture)

- **Listing Agent**: Main entry point + photo-to-listing conversion with intelligent routing to other agents
- **Stock Photo Agent**: Professional photo generation using internal API with style options
- **Pricing Agent**: Market comp analysis across eBay, Poshmark, Mercari, Depop with pricing strategies
- **Crosslisting Agent**: Platform-specific optimization (titles, descriptions, tags, categories)
- **Inventory Agent**: Dynamic UI generation with user preference learning and comprehensive inventory management

### Key Capabilities

- **Photo → Listing Workflow**: Upload image + description → full listing with title, description, price, category
- **Multi-Platform Optimization**: Automatic adaptation for eBay (detailed), Poshmark (branded), Depop (aesthetic), Mercari (practical)
- **Intelligent Pricing**: Fast Sale, Fair Market, High Anchor strategies with visual sell-through analysis
- **Stock Photo Generation**: Professional flat lay, model wearing, detail shots with background options
- **Dynamic UI**: Grid, table, card layouts with "Like this interface?" feedback system

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your environment variables:
   ```bash
   # Create a .env file with your OpenAI API key
   echo "OPENAI_API_KEY=your_api_key_here" > .env
   ```

## Usage

Run ResellerGPT:
```bash
python main.py
```

### Example Interactions

**Photo Listing (Starting with Listing Agent):**
```
> List this pair of shoes. They're size 9 men's Nikes.
[Upload photo] → Listing Agent analyzes image... 
✅ Nike Air Max 270 detected
📝 Generated listing → Hands off to Stock Photo Agent
📸 3 stock photos generated → Hands off to Pricing Agent  
💰 Suggested price: $78-85 → Hands off to Crosslisting Agent
🎯 Optimized for 4 platforms
```

**Inventory Management (via Listing Agent):**
```
> Show me my last 7 listed items
Listing Agent → parses inventory command → hands off to Inventory Agent
[Grid view with Edit/Relist buttons]
📊 2 active, 1 stale (26 days), Total value: $340
💡 Recommendation: Reduce price on Adidas hoodie by 10%
```

**Pricing Inquiry:**
```
> What should I price this Nike hoodie?
📈 Market analysis: $45-65 range, avg 8 days to sell
💵 Recommended: $55 (Fair Market) or $48 (Fast Sale)
📊 [Price vs Days to Sell graph]
```

## Architecture Benefits

### Modularity
- Each component has a single responsibility
- Easy to modify or extend individual agents
- Clean separation between tools, agents, and configuration

### Scalability
- Simple to add new agents or tools
- Configuration-driven agent behavior
- Extensible tool system

### Maintainability
- Well-organized codebase with clear structure
- Comprehensive documentation
- Type hints and docstrings throughout

## Implementation Status

🟢 **COMPLETE - Tier 1 Skeleton**: True swarm architecture with 5 autonomous agents and 40+ tools implemented as functional skeletons  
🟢 **COMPLETE - Swarm Architecture**: Removed central orchestrator, agents hand off tasks autonomously  
🟡 **TODO - Integration**: Connect with actual APIs (Vision, Stock Photos, eBay, etc.)  
🟡 **TODO - UI Components**: Implement React components for dynamic interfaces  
🟡 **TODO - Database**: Set up Redis + vector DB for memory and preferences  

## Adding New Agents

1. Create agent file in `agents/` directory following existing patterns
2. Implement tool functions in appropriate `tools/` module  
3. Add prompts to `config/prompts.py`
4. Update `agents/__init__.py` and `tools/__init__.py` 
5. Register agent in `main.py` create_multi_agent_system()

## Next Steps (Tier 2)

- **Memory System**: Global & local preference storage
- **Zero Decision Mode**: "I don't know what to do" → AI suggests actions
- **Analytics Agent**: Top-selling categories, time to sale insights
- **Voice Input**: Optional voice commands for hands-free operation

## API Integrations Needed

- **Vision**: Google Gemini Vision or PaddleOCR for image analysis
- **Stock Photos**: Internal Stock Photo Creator API
- **Pricing Data**: eBay API, web scraping for Poshmark/Mercari/Depop
- **Crosslisting**: Sidekick Tools API for marketplace posting
- **Memory**: Redis for preferences, vector DB for semantic search

## Development Notes

- All functions return skeleton responses with `"status": "skeleton"`
- TODO comments indicate where real integrations should be added
- Follows production-ready architecture patterns for easy expansion 