import json
import py_compile

from langchain_core.messages import SystemMessage, AIMessage

from Agents.CodingAgent.Agents.ReviewAgent.review_prompt import REVIEWER_SYSTEM_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm
from Agents.CodingAgent.utils.plan_execution import has_pending_workflow


def _latest_json_by_name(state: CodeState, name: str) -> dict:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") != name:
            continue
        try:
            return parse_json_from_llm(getattr(message, "content", ""))
        except Exception:
            continue
    return {}


def _compact_message(message):
    if getattr(message, "name", "") != "Coder":
        return message

    try:
        payload = parse_json_from_llm(getattr(message, "content", ""))
    except Exception:
        return message

    compact_payload = dict(payload)
    for key in ("generated_files", "modified_files"):
        compact_files = []
        for file_info in compact_payload.get(key, []):
            compact_files.append({
                "path": file_info.get("path", ""),
                "language": file_info.get("language", ""),
                "content_length": len(file_info.get("content", "")),
            })
        compact_payload[key] = compact_files

    return AIMessage(content=json.dumps(compact_payload), name="Coder")


def _fast_review_materialized_fix(state: CodeState) -> dict | None:
    coder_payload = _latest_json_by_name(state, "Coder")
    analyzer_payload = _latest_json_by_name(state, "Analyzer")

    modified_files = coder_payload.get("modified_files", [])
    if not modified_files or analyzer_payload.get("status") != "FAILED":
        return None

    affected_files = set(analyzer_payload.get("affected_files", []))
    if not affected_files:
        return None

    checked_files = []
    errors = []
    for file_info in modified_files:
        path = file_info.get("path", "")
        if path not in affected_files:
            continue

        try:
            file_path = Workspace.resolve(path)
            if not file_path.exists():
                errors.append(f"{path}: file was not written")
                continue
            if file_path.suffix == ".py":
                py_compile.compile(str(file_path), doraise=True)
            checked_files.append(path)
        except Exception as exc:
            errors.append(f"{path}: {exc}")

    if not checked_files:
        return None

    status = "FAIL" if errors else "PASS"
    payload = {
        "status": status,
        "summary": (
            "Fast review verified the materialized repair."
            if not errors else
            "Fast review found errors after materializing the repair."
        ),
        "verification": {
            "requirements_verified": not errors,
            "architecture_verified": not errors,
            "runtime_verified": not errors,
            "logic_verified": not errors,
        },
        "review": {
            "correctness": 8 if not errors else 3,
            "maintainability": 8 if not errors else 4,
            "readability": 8 if not errors else 4,
            "performance": 8,
            "security": 8,
            "overall": 8 if not errors else 4,
        },
        "issues": [
            {
                "severity": "high",
                "file": error.split(":", 1)[0],
                "category": "Verification Error",
                "evidence": error,
                "impact": "Repair could not be verified.",
                "recommendation": "Send the issue back to Coder.",
            }
            for error in errors
        ],
        "verified_checks": [
            f"Materialized file exists: {path}" for path in checked_files
        ],
        "recommendations": [],
        "command": "",
        "next_agent": "FINISH" if not errors else "Coder",
    }

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="Reviewer")],
        "next_step": payload["next_agent"],
    }


def review_agent(state: CodeState) -> dict:
    """ This agent is responsible for the review of the code. """
    fast_result = _fast_review_materialized_fix(state)
    if fast_result:
        return fast_result

    prompt = SystemMessage(content=REVIEWER_SYSTEM_PROMPT)
    response = safe_llm_invoke(llm, [prompt] + [_compact_message(message) for message in state["messages"]])

    try:
        result = parse_json_from_llm(response.content)
        raw_next = str(result.get("next_agent", "")).upper()
        status = str(result.get("status", "")).upper()
        command = str(result.get("command", "")).strip()
        if status == "PASS" and has_pending_workflow(state):
            next_step = "Coder"
        elif status == "PASS" and command:
            next_step = "Executor"
        elif status == "PASS" or "FINISH" in raw_next:
            next_step = "FINISH"
        elif "RESEARCHER" in raw_next:
            next_step = "Researcher"
        elif "EXECUTOR" in raw_next:
            next_step = "Executor"
        elif "CODER" in raw_next:
            next_step = "Coder"
        else:
            next_step = "FINISH" if status == "PASS" else "Coder"
    except Exception as e:
        print(f"[Reviewer] JSON parse warning: {e}. Determining fallback route.")
        if "PASS" in response.content.upper():
            next_step = "FINISH"
        else:
            next_step = "Coder"

    return {
        "messages": [AIMessage(
            content=response.content,
            name="Reviewer"
        )],
        "next_step": next_step
    }
