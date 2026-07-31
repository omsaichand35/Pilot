from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


def file_review_router(state: CodeState) -> str:
    """
    Route after FileReviewer:
    - 'Coder'             → file failed and retry < MAX
    - 'Reviewer'          → all files done (queue empty, PASS) OR retries exhausted (escalate)
    - 'FILE_MATERIALIZER' → file passed AND speculative coder returned JSON
    - 'FILESYSTEM_TOOLS'  → file passed AND speculative coder returned tool calls
    - 'FileReviewer'      → file passed AND speculative coder bypassed tool checks (edge case)

    The actual routing decision is already written into next_step by file_reviewer_agent.
    """
    return state.get("next_step", "Reviewer")
