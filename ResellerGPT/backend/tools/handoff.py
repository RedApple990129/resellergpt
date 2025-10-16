from typing import Annotated
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from langchain_core.messages import ToolMessage


def create_handoff_tool(*, agent_name: str, description: str | None = None):
    name = f"handoff_to_{agent_name}"
    description = description or f"Hand off to {agent_name} agent"

    @tool(name, description=description)
    def handoff_tool(
        state: Annotated[dict, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        tool_message = ToolMessage(
            content=f"Handing off to {agent_name}",
            tool_call_id=tool_call_id,
        )
        updates = {
            "messages": state.get("messages", []) + [tool_message],
            "active_agent": agent_name,
        }
        return Command(
            goto=agent_name,
            update=updates,
            graph=Command.PARENT,
        )

    return handoff_tool 