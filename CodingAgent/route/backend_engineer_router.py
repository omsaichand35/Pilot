from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def backend_engineer_router(state: CodeState) -> Literal["Coder"]:
    """Backend Engineer always hands the backend contract to Coder."""
    return "Coder"
