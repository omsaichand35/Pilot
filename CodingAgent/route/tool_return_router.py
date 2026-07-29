from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def tool_return_router(state: CodeState) -> Literal["Analyzer", "Researcher", "Coder", "Executor"]:
    """Return shared tool-node output to the agent that requested the tool."""
    for message in reversed(state["messages"]):
        if hasattr(message, "tool_calls") and message.tool_calls:
            caller = getattr(message, "name", "")
            if caller == "Analyzer":
                return "Analyzer"
            if caller == "Researcher":
                return "Researcher"
            if caller == "Executor":
                return "Executor"
            return "Coder"

    return "Coder"
