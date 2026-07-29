from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


FILESYSTEM_TOOL_NAMES = {
    "read_file",
    "write_file",
    "create_file",
    "delete_file",
    "rename_file",
    "move_file",
    "list_directory",
    "create_directory",
    "file_exists",
    "directory_exists",
    "search_files",
    "search_text",
}


def analyze_router(state: CodeState) -> Literal["FILESYSTEM_TOOLS", "TERMINAL_TOOLS", "Coder", "FINISH"]:
    """Route Analyzer tool requests or final analysis decisions."""
    messages = state["messages"]
    last_message = messages[-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        tool_name = last_message.tool_calls[0].get("name", "")
        return "FILESYSTEM_TOOLS" if tool_name in FILESYSTEM_TOOL_NAMES else "TERMINAL_TOOLS"

    return state.get("next_step", "FINISH")
