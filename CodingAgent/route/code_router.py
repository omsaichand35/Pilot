from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState


# Guard against infinite self-loops when the Coder keeps returning
# progress-only responses with no file content.
_consecutive_empty = 0
MAX_EMPTY_RETRIES = 3


def coder_router(state: CodeState) -> str:
    """Route after the Coder node.

    - Tool calls            → FILESYSTEM_TOOLS   (let the tool run)
    - JSON with file content → FILE_MATERIALIZER (persist & review)
    - Filesystem tool used   → FileReviewer      (tool already wrote it, bypass materializer)
    - Progress-only / empty  → Coder             (retry, up to MAX_EMPTY_RETRIES)
    """
    global _consecutive_empty

    messages = state.get("messages", [])
    if not messages:
        return "Coder"
    
    last_message = messages[-1]

    # ── 1. Tool calls: route to tools ──────────────────────────────
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        _consecutive_empty = 0
        return "FILESYSTEM_TOOLS"

    # ── 2. Check whether the response carries actual file content ──
    content = getattr(last_message, "content", "")
    has_file_content = (
        '"content"' in content
        and ('"generated_files"' in content or '"modified_files"' in content)
    )

    if has_file_content:
        _consecutive_empty = 0
        return "FILE_MATERIALIZER"

    # ── 3. Check if the LLM just finished writing a file via tool calls
    wrote_file_via_tool = False
    for msg in reversed(messages):
        if getattr(msg, "type", "") == "human":
            break  # Stop at the start of this turn
        if getattr(msg, "type", "") == "tool" and getattr(msg, "name", "") in ("create_file", "write_file", "write_to_file", "replace_file_content"):
            wrote_file_via_tool = True
            break
            
    if wrote_file_via_tool:
        _consecutive_empty = 0
        return state.get("next_step", "Reviewer")

    # ── 4. Progress-only response — nothing to materialize ─────────
    _consecutive_empty += 1
    if _consecutive_empty >= MAX_EMPTY_RETRIES:
        # Safety valve: after N empty rounds, let FILE_MATERIALIZER
        # produce a clear error message that forces the Coder to comply.
        _consecutive_empty = 0
        return "FILE_MATERIALIZER"

    return "Coder"
