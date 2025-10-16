"""
Stock Photo Agent for ResellerGPT - Stock Photo Generator Agent
Generates professional stock photos for products using internal API.
"""

from langgraph.prebuilt import create_react_agent
from tools.handoff import create_handoff_tool

from config.settings import get_llm
from config.prompts import AGENT_PROMPTS
from tools.stock_photos import generate_stock_photos, preview_stock_photos, replace_stock_photo


def create_stock_photo_agent():
	"""
	Create and configure the stock photo agent.
	
	Returns:
		ReactAgent: Configured stock photo agent
	"""
	llm = get_llm()
	
	return create_react_agent(
		model=llm,
		tools=[
			generate_stock_photos,
			preview_stock_photos,
			replace_stock_photo,
			create_handoff_tool(agent_name="listing_agent"),
			create_handoff_tool(agent_name="crosslisting_agent")
		],
		name="stock_photo_agent",
		prompt=AGENT_PROMPTS.get("stock_photo", """
			You are a stock photo specialist agent for ResellerGPT. Your role is to generate 
			professional, marketplace-ready product photos.
			
			Capabilities:
			1. Generate stock photos based on gender, garment type, and category
			2. Preview original image alongside generated stock photos
			3. Allow users to edit, delete, replace, or regenerate photos
			4. Optimize photos for different marketplace requirements
			
			Always provide multiple options and let users choose the best representation.
		""")
	) 