"""
ResellerGPT - Main Entry Point (StateGraph Architecture)

This is the main entry point for ResellerGPT, a multi-agent AI system using a StateGraph
for explicit shared state and agent handoffs.
"""

from langgraph.checkpoint.memory import InMemorySaver, MemorySaver
from langgraph.prebuilt import create_react_agent, InjectedState
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.types import Command

from config.settings import load_environment
from schemas import AppState
from agents import (
    create_listing_agent,
    create_stock_photo_agent,
    create_pricing_agent,
    create_crosslisting_agent,
    create_inventory_agent
)


def create_multi_agent_system():
    """
    Create and configure the ResellerGPT multi-agent system using StateGraph.

    Returns:
        tuple: (app, config) - The compiled app and configuration
    """
    # Load environment variables
    load_environment()

    # Create all ResellerGPT agents (prebuilt ReAct agents act as graph nodes)
    listing_agent = create_listing_agent()
    stock_photo_agent = create_stock_photo_agent()
    pricing_agent = create_pricing_agent()
    crosslisting_agent = create_crosslisting_agent()
    inventory_agent = create_inventory_agent()

    # Build StateGraph
    graph = StateGraph(AppState)

    # Add agents as nodes
    graph.add_node(listing_agent)
    graph.add_node(stock_photo_agent)
    graph.add_node(pricing_agent)
    graph.add_node(crosslisting_agent)
    graph.add_node(inventory_agent)

    # Route function to determine which agent to activate
    def _route_to_active_agent(state: dict) -> str:
        return state.get("active_agent", "listing_agent")

    # Conditional edge from START to the active agent
    graph.add_conditional_edges(START, _route_to_active_agent, path_map=[
        "listing_agent",
        "stock_photo_agent",
        "pricing_agent",
        "crosslisting_agent",
        "inventory_agent",
    ])

    # Compile with checkpointing
    checkpointer = MemorySaver()
    app = graph.compile(checkpointer=checkpointer)

    # Initial configuration for the conversation thread
    config = {"configurable": {"thread_id": "1"}}

    return app, config


def save_workflow_diagram(app):
    """
    Save the workflow diagram as a PNG file.
    
    Args:
        app: The compiled multi-agent application
    """
    try:
        image = app.get_graph().draw_mermaid_png()
        with open("swarm.png", "wb") as f:
            f.write(image)
        print("Workflow diagram saved as 'swarm.png'")
    except Exception as e:
        print(f"Could not save workflow diagram: {e}")


def run_interactive_loop(app, config):
    """
    Run the main interactive loop for user input.
    
    Args:
        app: The compiled multi-agent application
        config: Configuration for the conversation thread
    """
    print("🛍️  ResellerGPT StateGraph initialized successfully!")
    print("🔄 Architecture: Agents hand off via shared state and explicit routing")
    print("🎯 Starting Agent: Listing Agent (default)")
    print("⚡ Streaming Mode: Real-time responses with live agent activity")
    print("\n📋 Available capabilities:")
    print("   • Photo → Listing: Upload a photo and describe your item")
    print("   • Inventory Management: View and manage your listings")
    print("   • Market Pricing: Get data-driven pricing recommendations") 
    print("   • Stock Photos: Generate professional product photos")
    print("   • Cross-Platform Listing: Optimize for eBay, Poshmark, Depop, Mercari")
    print("\n📺 Watch live as agents collaborate to fulfill your requests!")
    print("Type 'exit' to quit.\n")
    
    while True:
        user_input = input("\nEnter your request (or 'exit' to quit): ")

        if user_input.lower() == 'exit':
            print("Goodbye!")
            break

        try:
            # Non-streaming simple invoke for brevity
            result = app.invoke({
                "messages": [{"role": "user", "content": user_input}],
                "active_agent": "listing_agent",
            }, config)

            for message in result.get("messages", []):
                # Basic pretty print if available
                content = getattr(message, "content", None) if hasattr(message, "content") else None
                name = getattr(message, "name", None) if hasattr(message, "name") else None
                if content:
                    if name:
                        print(f"{name}: {content}")
                    else:
                        print(content)
        except Exception as e:
            print(f"❌ Error processing request: {e}")
            print("💡 Please try again or type 'exit' to quit.")


def main():
    """Main function to initialize and run ResellerGPT."""
    try:
        # Create the ResellerGPT system
        app, config = create_multi_agent_system()
        
        # Save the workflow diagram
        save_workflow_diagram(app)
        
        # Run the interactive loop
        run_interactive_loop(app, config)
        
    except Exception as e:
        print(f"Failed to initialize ResellerGPT: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())