from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def materialize_router(state: CodeState) -> Literal["Coder", "FileReviewer", "Reviewer"]:
    """Route after FILE_MATERIALIZER:
    - 'Coder'        → incomplete materialization, retry
    - 'FileReviewer' → file-by-file pipeline active, review this single file
    - 'Reviewer'     → legacy full review (no file pipeline)
    """
    next_step = state.get("next_step", "Reviewer")
    if next_step in {"Coder", "FileReviewer", "Reviewer"}:
        return next_step
    return "Reviewer"
