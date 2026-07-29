from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def ml_supervisor_router(state: CodeState) -> Literal["Coder"]:
    """ML Supervisor always hands the ML execution DAG to Coder."""
    return "Coder"
