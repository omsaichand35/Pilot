import ast
import json
import re

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from Agents.CodingAgent.Agents.CodeAgent.coder_prompt import CODER_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.tools.registry import ALL_TOOLS
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm
from Agents.CodingAgent.utils.plan_execution import (
    build_file_queue,
    completed_workflow_ids,
    latest_plan,
    next_workflow_item,
    scoped_task_contract,
    scoped_task_message,
    target_paths_for_item,
)
from Agents.CodingAgent.utils.project_context import project_context_message

coding_llm = llm.bind_tools(ALL_TOOLS)


def _latest_json_message(state: CodeState) -> dict:
    for message in reversed(state["messages"]):
        content = getattr(message, "content", "")
        if not content:
            continue
        try:
            parsed = parse_json_from_llm(content)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return {}


def _target_files(payload: dict) -> list[str]:
    targets = []
    for task in payload.get("tasks", []):
        targets.extend(task.get("target", []))
    task_contract = payload.get("task_contract", {})
    if isinstance(task_contract, dict):
        targets.extend(task_contract.get("targets", []))
    return sorted({target for target in targets if target})


def _language_for(path: str) -> str:
    if path.endswith(".py"):
        return "python"
    if path.endswith(".js"):
        return "javascript"
    if path.endswith(".json"):
        return "json"
    if path.endswith(".md"):
        return "markdown"
    return "text"


def _function_params_at_line(source: str, line_number: int) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    best = None
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        end_lineno = getattr(node, "end_lineno", node.lineno)
        if node.lineno <= line_number <= end_lineno:
            if best is None or node.lineno >= best.lineno:
                best = node

    if best is None:
        return []
    return [arg.arg for arg in best.args.args]


def _auto_fix_undefined_assignment(payload: dict) -> dict | None:
    if not isinstance(payload, dict):
        return None
    checks = payload.get("static_checks", []) + payload.get("runtime_checks", [])
    for check in checks:
        stderr = str(check.get("stderr", ""))
        path = str(check.get("file", ""))
        undefined_match = re.search(
            r"(?:undefined name|name) [`']?([A-Za-z_][A-Za-z0-9_]*)[`']?",
            stderr,
            re.IGNORECASE,
        )
        line_match = re.search(r":(\d+)\b", stderr) or re.search(r"line (\d+)", stderr, re.IGNORECASE)
        if not undefined_match or not line_match:
            continue
        undefined_name = undefined_match.group(1)
        line_text = line_match.group(1)

        path = path.replace("\\", "/")
        if "workspace/projects/" in path.lower():
            marker = "workspace/projects/"
            path = path[path.lower().index(marker) + len(marker):]
            parts = path.split("/", 1)
            if len(parts) == 2:
                path = parts[1]

        line_number = int(line_text)
        file_path = Workspace.resolve(path)
        if not file_path.exists():
            continue
        content = file_path.read_text(encoding="utf-8")
        lines = content.splitlines(keepends=True)
        if line_number < 1 or line_number > len(lines):
            continue

        params = [param for param in _function_params_at_line(content, line_number) if param != "self"]
        replacement = params[0] if params else None
        if not replacement:
            continue

        original_line = lines[line_number - 1]
        if undefined_name not in original_line:
            continue

        lines[line_number - 1] = original_line.replace(undefined_name, replacement, 1)
        new_content = "".join(lines)
        return {
            "status": "success",
            "summary": f"Fixed undefined name `{undefined_name}` in {path} by using `{replacement}` from the current function parameters.",
            "completed_tasks": [1],
            "generated_files": [],
            "modified_files": [{
                "path": path,
                "language": _language_for(path),
                "content": new_content,
            }],
            "warnings": [],
            "errors": [],
            "next_agent": "Reviewer",
        }

    return None


def _file_context_message(payload: dict) -> HumanMessage | None:
    targets = _target_files(payload)
    if not targets:
        return None

    sections = []
    for target in targets:
        try:
            file_path = Workspace.resolve(target)
            if file_path.exists() and file_path.is_file():
                sections.append(f"File: {target}\n```{_language_for(target)}\n{file_path.read_text(encoding='utf-8')}\n```")
        except Exception:
            continue

    if not sections:
        return None

    return HumanMessage(content=(
        "You must fix the target files and return full updated file contents in modified_files. "
        "Do not return only an analysis summary.\n\n" + "\n\n".join(sections)
    ))


def _designer_context_message(state: CodeState) -> HumanMessage | None:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") != "Designer":
            continue
        content = getattr(message, "content", "")
        if not content:
            continue
        return HumanMessage(content=(
            "A Designer Agent has provided the design contract below. "
            "Implement it faithfully, including responsive behavior, component states, "
            "accessibility, and platform-specific implementation guidance.\n\n"
            f"{content}"
        ))
    return None


def _scoped_generation_messages(state: CodeState) -> list | None:
    plan = latest_plan(state)
    if not plan:
        return None

    current_item = next_workflow_item(plan, completed_workflow_ids(state))
    if not current_item:
        return None

    contract = scoped_task_contract(plan, current_item, state)
    target_paths = target_paths_for_item(current_item)

    messages = []
    original_request = None
    for message in state["messages"]:
        if getattr(message, "type", "") == "human":
            original_request = message
            break

    if original_request:
        messages.append(HumanMessage(content=(
            "Original user request for the overall project:\n"
            f"{getattr(original_request, 'content', '')}"
        )))

    messages.append(scoped_task_message(contract))
    messages.append(project_context_message(target_paths))
    return messages


def _single_file_message(state: CodeState, file_path: str) -> HumanMessage:
    """
    Build a tightly-scoped HumanMessage for one file only.
    Uses the Planner's plan to find what the file should do.
    """
    plan = latest_plan(state)
    purpose = ""
    file_manifest = []

    if plan:
        file_manifest = plan.get("files", [])
        for item in plan.get("workflow", []):
            targets = item.get("target", [])
            if isinstance(targets, str):
                targets = [targets]
            if file_path in targets:
                purpose = item.get("description", item.get("task", ""))
                break

    contract = {
        "task_type": "file_by_file_generation",
        "objective": plan.get("objective", "") if plan else "",
        "current_file": file_path,
        "purpose": purpose,
        "file_manifest": file_manifest,
        "constraints": [
            "Generate ONLY the file listed in current_file.",
            "Return exactly one entry in generated_files.",
            "Do NOT generate any other files.",
            "The file must be complete — no stubs, no TODOs that break functionality.",
            "Use the file_manifest as the source of truth for project structure.",
        ],
    }

    original_request = ""
    for message in state["messages"]:
        if getattr(message, "type", "") == "human":
            original_request = getattr(message, "content", "")
            break

    lines = []
    if original_request:
        lines.append(f"Original project request:\n{original_request}\n")
    lines.append(
        "FILE-BY-FILE MODE ACTIVE.\n"
        "Generate ONLY the following single file. "
        "Do not generate any other files in this response.\n\n"
        + json.dumps(contract, indent=2)
    )
    return HumanMessage(content="\n".join(lines))


def _should_use_file_by_file(state: CodeState) -> bool:
    """Return True when the file-by-file pipeline is or should be active."""
    if state.get("current_file"):
        return True
    if state.get("file_queue"):
        return True
    plan = latest_plan(state)
    return bool(plan)


def coding_agent(state: CodeState) -> dict:
    """ This agent is responsible for coding the project."""
    payload = _latest_json_message(state)
    auto_fix = _auto_fix_undefined_assignment(payload)
    if auto_fix:
        return {
            "messages": [AIMessage(content=json.dumps(auto_fix), name="Coder")],
            "next_step": "FileReviewer"
        }

    # ----------------------------------------------------------------
    # FILE-BY-FILE PIPELINE
    # ----------------------------------------------------------------
    queue: list[str] = list(state.get("file_queue", []))
    current_file: str = state.get("current_file", "")

    # Seed the queue on first entry if a Planner plan exists
    if not queue and not current_file:
        plan = latest_plan(state)
        if plan:
            queue = build_file_queue(plan)

    # Pop the next file from the queue if we don't have a current file
    state_updates: dict = {}
    if not current_file and queue:
        current_file = queue.pop(0)
        state_updates["file_queue"] = queue
        state_updates["current_file"] = current_file
        state_updates["file_retry_count"] = 0
    elif current_file:
        # Retrying the same file — keep queue unchanged
        state_updates["file_queue"] = queue

    if current_file:
        # Single-file mode: build a focused contract for exactly this file
        prompt = SystemMessage(content=CODER_PROMPT)
        single_file_msg = _single_file_message(state, current_file)
        project_ctx = project_context_message([current_file])
        designer_context = _designer_context_message(state)
        messages = [prompt, single_file_msg, project_ctx]
        if designer_context:
            messages.append(designer_context)
        response = safe_llm_invoke(coding_llm, messages)
        response.name = "Coder"
        return {
            "messages": [response],
            "next_step": "FileReviewer",
            **state_updates,
        }

    # ----------------------------------------------------------------
    # FALLBACK: legacy full-context mode (no plan / non-phased task)
    # ----------------------------------------------------------------
    prompt = SystemMessage(content=CODER_PROMPT)
    messages = [prompt]
    scoped_messages = None
    if not isinstance(payload, dict) or not (
        isinstance(payload.get("task_contract"), dict)
        or payload.get("status") in {"FAILED", "FAIL"}
        or payload.get("static_checks")
        or payload.get("runtime_checks")
    ):
        scoped_messages = _scoped_generation_messages(state)

    messages.extend(scoped_messages or list(state["messages"]))
    file_context = _file_context_message(payload)
    if file_context:
        messages.append(file_context)
    designer_context = _designer_context_message(state)
    if designer_context:
        messages.append(designer_context)
    response = safe_llm_invoke(coding_llm, messages)
    response.name = "Coder"

    return {
        "messages" : [response],
        "next_step": "Reviewer"
    }
