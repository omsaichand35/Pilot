import json
from concurrent.futures import ThreadPoolExecutor

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from Agents.CodingAgent.Agents.FileReviewerAgent.file_reviewer_prompt import FILE_REVIEWER_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import review_llm, safe_llm_invoke
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm
from Agents.CodingAgent.Agents.CodeAgent.coding_agent import coding_agent

MAX_FILE_RETRIES = 3


def _read_current_file(state: CodeState) -> str | None:
    """Return the on-disk content of the current_file, or None if not written yet."""
    current_file = state.get("current_file", "")
    if not current_file:
        return None
    try:
        file_path = Workspace.resolve(current_file)
        if file_path.exists() and file_path.is_file():
            return file_path.read_text(encoding="utf-8")
    except Exception:
        pass
    return None


def _file_from_last_coder_message(state: CodeState, current_file: str) -> str | None:
    """
    Pull the file content from the most recent Coder message for current_file,
    as a fallback when the on-disk file isn't available yet.
    """
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") != "Coder":
            continue
        try:
            payload = parse_json_from_llm(getattr(message, "content", ""))
        except Exception:
            continue
        for key in ("generated_files", "modified_files"):
            for file_info in payload.get(key, []):
                if isinstance(file_info, dict) and file_info.get("path") == current_file:
                    return file_info.get("content", "")
    return None


def _build_purpose(state: CodeState, current_file: str) -> str:
    """
    Try to find the purpose/description of current_file from the Planner's workflow.
    """
    for message in state["messages"]:
        if getattr(message, "name", "") != "Planner":
            continue
        try:
            payload = parse_json_from_llm(getattr(message, "content", ""))
        except Exception:
            continue
        for item in payload.get("workflow", []):
            targets = item.get("target", [])
            if isinstance(targets, str):
                targets = [targets]
            if current_file in targets:
                return item.get("description", item.get("task", ""))
    return ""


def file_reviewer_agent(state: CodeState) -> dict:
    """
    Review a single file using review_llm.

    Runs the review for the current_file, while concurrently running the coding_agent
    for the next file in the queue (speculative execution).
    """
    current_file = state.get("current_file", "")
    retry_count = state.get("file_retry_count", 0)
    queue: list[str] = list(state.get("file_queue", []))

    # Read the file content
    content = _read_current_file(state) or _file_from_last_coder_message(state, current_file)

    if not content:
        # Nothing to review — treat as a fail and ask Coder to regenerate
        result = {
            "status": "FAIL",
            "file": current_file,
            "summary": f"File '{current_file}' was not found on disk after materialization.",
            "issues": [
                {
                    "severity": "critical",
                    "line": "N/A",
                    "category": "Completeness",
                    "evidence": "File does not exist after FILE_MATERIALIZER ran.",
                    "recommendation": "Regenerate this file with complete content.",
                }
            ],
        }
        next_step = "Coder"
        return {
            "messages": [AIMessage(content=json.dumps(result, indent=2), name="FileReviewer")],
            "next_step": next_step,
            "file_retry_count": retry_count + 1,
        }

    purpose = _build_purpose(state, current_file)
    purpose_note = f"\nStated purpose of this file: {purpose}" if purpose else ""

    user_message = HumanMessage(
        content=(
            f"Review this single file.{purpose_note}\n\n"
            f"File path: {current_file}\n\n"
            f"```\n{content}\n```"
        )
    )

    prompt = SystemMessage(content=FILE_REVIEWER_PROMPT)

    def run_review():
        return safe_llm_invoke(review_llm, [prompt, user_message])

    def run_coder_next():
        if not queue:
            return None
        # Construct state for the NEXT file
        next_state = dict(state)
        next_state["current_file"] = ""  # Force coding_agent to pop from queue
        next_state["file_queue"] = list(queue)
        return coding_agent(next_state)

    # Concurrently run the reviewer and speculatively run the coder for the next file
    with ThreadPoolExecutor(max_workers=2) as pool:
        review_future = pool.submit(run_review)
        coder_future = pool.submit(run_coder_next)
        
        response = review_future.result()
        coder_result = coder_future.result()

    # Parse the review result
    try:
        result = parse_json_from_llm(response.content)
        status = str(result.get("status", "FAIL")).upper()
    except Exception:
        status = "PASS" if "PASS" in response.content.upper() else "FAIL"
        result = {"status": status, "file": current_file, "summary": response.content, "issues": []}

    review_message = AIMessage(content=json.dumps(result, indent=2), name="FileReviewer")

    if status == "PASS":
        if queue and coder_result:
            # Speculative execution succeeded! 
            # We already have the next file's coder messages.
            # Use coder_router to dynamically determine the right destination.
            from Agents.CodingAgent.route.code_router import coder_router
            
            temp_state = dict(state)
            temp_state["messages"] = temp_state.get("messages", []) + [review_message] + coder_result.get("messages", [])
            next_node = coder_router(temp_state)
            
            return {
                "messages": [review_message] + coder_result.get("messages", []),
                "next_step": next_node,
                "current_file": coder_result.get("current_file", ""),
                "file_queue": coder_result.get("file_queue", []),
                "file_retry_count": coder_result.get("file_retry_count", 0),
            }
        else:
            # Queue is empty, all done.
            return {
                "messages": [review_message],
                "next_step": "Reviewer",
                "current_file": "",
                "file_retry_count": 0,
            }
    else:
        # FAIL
        if retry_count >= MAX_FILE_RETRIES - 1:
            # Exhausted retries — escalate to the full Reviewer
            print(f"[FileReviewer] '{current_file}' failed {retry_count + 1} times. Escalating to full Reviewer.")
            return {
                "messages": [review_message],
                "next_step": "Reviewer",
                "current_file": "",
                "file_retry_count": 0,
            }
        else:
            # Retry — Coder must fix this file. (Speculative coder result is discarded).
            return {
                "messages": [review_message],
                "next_step": "Coder",
                "file_retry_count": retry_count + 1,
            }
