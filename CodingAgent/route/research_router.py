from typing import Literal

from Agents.CodingAgent.route.analyze_router import FILESYSTEM_TOOL_NAMES
from Agents.CodingAgent.State.code_state import CodeState

WEB_TOOL_NAMES = {"web_search"}

def research_router(state: CodeState) -> Literal["FILESYSTEM_TOOLS", "WEB_TOOLS", "Planner", "Analyzer", "Designer", "BackendEngineer", "MLSupervisor", "Coder", "FINISH"]:
    """Route Researcher tool requests or final handoff decisions."""
    messages = state["messages"]
    last_message = messages[-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        tool_name = last_message.tool_calls[0].get("name", "")
        if tool_name in FILESYSTEM_TOOL_NAMES:
            return "FILESYSTEM_TOOLS"
        if tool_name in WEB_TOOL_NAMES:
            return "WEB_TOOLS"

    return state.get("next_step", "FINISH")
