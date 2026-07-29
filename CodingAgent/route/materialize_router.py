from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def materialize_router(state: CodeState) -> Literal["Coder", "Reviewer"]:
    """Route incomplete materialization back to Coder, otherwise continue to Reviewer."""
    return state.get("next_step", "Reviewer")
