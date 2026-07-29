from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


def execute_router(state: CodeState) -> Literal["TERMINAL_TOOLS", "Reviewer", "FINISH"]:
    """
    Checks if Executor requested tool execution or evaluates execution outcome.
    If executed successfully without errors -> FINISH.
    If errors occurred -> Reviewer.
    """
    messages = state["messages"]
    last_message = messages[-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "TERMINAL_TOOLS"

    content = getattr(last_message, "content", "")
    try:
        data = parse_json_from_llm(content)
        status = str(data.get("status", "")).upper()
        exec_info = data.get("execution", {})
        success = exec_info.get("success", False) if isinstance(exec_info, dict) else False
        return_code = exec_info.get("return_code", -1) if isinstance(exec_info, dict) else -1

        next_agent = str(data.get("next_agent", "")).upper()
        if "FINISH" in next_agent or (status == "SUCCESS" and success and return_code == 0):
            return "FINISH"
        else:
            return "Reviewer"
    except Exception:
        if "SUCCESS" in content.upper() and "FAILED" not in content.upper() and "ERROR" not in content.upper():
            return "FINISH"
        return "Reviewer"