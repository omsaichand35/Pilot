from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def coder_router(state: CodeState) -> Literal["FILESYSTEM_TOOLS", "FILE_MATERIALIZER"]:
    """Check if the Coder requested a tool call or is returning back to Reviewer."""

    messages = state["messages"]
    last_message = messages[-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "FILESYSTEM_TOOLS"
    return "FILE_MATERIALIZER"
