import json

from langchain_core.messages import HumanMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


def latest_json_by_name(state: CodeState, name: str) -> dict:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") != name:
            continue
        try:
            payload = parse_json_from_llm(getattr(message, "content", ""))
        except Exception:
            continue
        if isinstance(payload, dict):
            return payload
    return {}


def latest_plan(state: CodeState) -> dict:
    plan = latest_json_by_name(state, "Planner")
    return plan if isinstance(plan.get("workflow"), list) else {}


def latest_user_text(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            return str(getattr(message, "content", ""))
    return ""


def completed_workflow_ids(state: CodeState) -> set[int]:
    completed = set()
    for message in state["messages"]:
        if getattr(message, "name", "") != "Coder":
            continue
        try:
            payload = parse_json_from_llm(getattr(message, "content", ""))
        except Exception:
            continue
        for task_id in payload.get("completed_tasks", []):
            try:
                completed.add(int(task_id))
            except (TypeError, ValueError):
                continue
    return completed


def next_workflow_item(plan: dict, completed: set[int]) -> dict | None:
    for item in plan.get("workflow", []):
        try:
            item_id = int(item.get("id"))
        except (TypeError, ValueError):
            continue
        if item_id in completed:
            continue
        dependencies = item.get("depends_on", [])
        if all(int(dep) in completed for dep in dependencies):
            return item
    return None


def has_pending_workflow(state: CodeState) -> bool:
    plan = latest_plan(state)
    if not plan:
        return False
    return next_workflow_item(plan, completed_workflow_ids(state)) is not None


def target_paths_for_item(item: dict | None) -> list[str]:
    if not item:
        return []
    targets = item.get("target", [])
    if isinstance(targets, str):
        return [targets]
    return [target for target in targets if isinstance(target, str)]


def scoped_task_contract(plan: dict, item: dict, state: CodeState) -> dict:
    files = plan.get("files", [])
    target_paths = set(target_paths_for_item(item))
    target_manifest = [
        file_info for file_info in files
        if isinstance(file_info, dict) and file_info.get("path") in target_paths
    ]

    return {
        "task_type": "phased_generation",
        "objective": plan.get("objective", latest_user_text(state)),
        "project": plan.get("project", {}),
        "phase_strategy": (
            "Generate this project incrementally. Implement only the current workflow item. "
            "Earlier files may be improved only when needed for the current item."
        ),
        "file_manifest": files,
        "current_task": item,
        "tasks": [item],
        "target_manifest": target_manifest,
        "constraints": [
            "Return only complete contents for files touched in this phase.",
            "Do not generate unrelated files or future workflow items.",
            "Keep this response small enough to avoid API timeouts.",
            "Use the existing project context as the source of truth for previous phases.",
        ],
        "next_agent": "Coder",
    }


def scoped_task_message(contract: dict) -> HumanMessage:
    return HumanMessage(
        content=(
            "Scoped task contract for the current generation phase. "
            "Implement only this phase.\n"
            + json.dumps(contract, indent=2)
        )
    )
