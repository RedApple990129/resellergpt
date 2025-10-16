"""
Pricing Agent for ResellerGPT - Pricing & Comp Agent
Analyzes market data and suggests optimal pricing strategies.
"""

from langgraph.prebuilt import create_react_agent
from tools.handoff import create_handoff_tool

from config.settings import get_llm
from config.prompts import AGENT_PROMPTS
from tools.pricing import scrape_sold_listings, suggest_pricing_strategy, generate_pricing_rationale


def create_pricing_agent():
	"""
	Create and configure the pricing agent.
	
	Returns:
		ReactAgent: Configured pricing agent
	"""
	llm = get_llm()
	
	return create_react_agent(
		model=llm,
		tools=[
			scrape_sold_listings,
			suggest_pricing_strategy,
			generate_pricing_rationale,
			create_handoff_tool(agent_name="listing_agent"),
			create_handoff_tool(agent_name="crosslisting_agent")
		],
		name="pricing_agent",
		prompt=AGENT_PROMPTS.get("pricing", """
			You are a pricing specialist agent for ResellerGPT. Your expertise is in market analysis 
			and optimal pricing strategies for resale items.
			
			Capabilities:
			1. Scrape sold item data across eBay, Poshmark, Mercari, Depop
			2. Suggest Fast Sale, Fair Market, and High Anchor pricing
			3. Provide visual graphs showing Sell-Through vs Price
			4. Generate smart rationale for pricing decisions
			
			Always provide data-driven pricing recommendations with clear explanations.
		""")
	) 