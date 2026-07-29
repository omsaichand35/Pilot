from langchain_core.messages import SystemMessage
from langgraph.graph import add_messages

from Agents.CodingAgent.Agents.Supervisor.supervisor_prompt import SUPERVISOR_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke


ML_INTENT_TERMS = (
    "machine learning",
    "ml project",
    "train a model",
    "train model",
    "model training",
    "predict",
    "prediction",
    "classifier",
    "classification",
    "regression",
    "clustering",
    "forecast",
    "forecasting",
    "accuracy",
    "precision",
    "recall",
    "f1",
    "rmse",
    "mae",
)

ML_DATA_TERMS = (
    "dataset",
    "data set",
    "csv",
    "xlsx",
    "parquet",
    "target column",
    "label column",
    "problem statement",
)


def _is_ml_task(text: str) -> bool:
    """Only route explicit ML project requests to MLSupervisor."""
    lowered = text.lower()
    has_ml_intent = any(term in lowered for term in ML_INTENT_TERMS)
    has_data_context = any(term in lowered for term in ML_DATA_TERMS)
    return has_ml_intent and has_data_context


def supervisor_node(state: CodeState) -> dict:
    latest_user_text = ""
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            latest_user_text = getattr(message, "content", "")
            break

    lowered = latest_user_text.lower()
    is_build_request = any(word in lowered for word in ("build", "create", "make", "implement", "add"))

    if _is_ml_task(latest_user_text):
        return {
            "next_step": "MLSupervisor"
        }

    if is_build_request:
        return {
            "next_step": "Planner"
        }

    if any(word in lowered for word in ("research", "context", "summarize", "understand", "patterns")) and any(
        word in lowered for word in ("folder", "project", "code", "files", "repo", "repository", "workspace")
    ):
        return {
            "next_step": "Researcher"
        }

    if not is_build_request and any(word in lowered for word in ("design", "ui", "ux", "interface", "responsive", "mobile", "desktop")) and any(
        word in lowered for word in ("app", "page", "screen", "website", "frontend", "web", "layout")
    ):
        return {
            "next_step": "Designer"
        }

    if not is_build_request and any(word in lowered for word in ("backend", "api", "database", "schema", "endpoint", "server", "auth", "authentication", "authorization", "service", "integration")) and any(
        word in lowered for word in ("design", "plan", "architecture", "contract", "routes", "model", "models")
    ):
        return {
            "next_step": "BackendEngineer"
        }

    if any(word in lowered for word in ("analyze", "analyse", "debug", "inspect")) and any(
        word in lowered for word in ("folder", "project", "code", "files", "runtime", "syntax")
    ):
        return {
            "next_step": "Analyzer"
        }

    if any(word in lowered for word in ("run", "start", "execute", "compile", "launch")) and any(
        word in lowered for word in ("folder", "project", "code", "files", "runtime", "syntax")
    ):
        return {
            "next_step": "Executor"
        }

    system_prompt = SystemMessage(
        content = SUPERVISOR_PROMPT
    )

    response = safe_llm_invoke(llm, [system_prompt] + list(state["messages"]))
    raw_decision = response.content.strip().upper()

    if "FINISH" in raw_decision:
        decision = "FINISH"
    elif "EXECUTOR" in raw_decision:
        decision = "Executor"
    elif "PLANNER" in raw_decision:
        decision = "Planner"
    elif "RESEARCHER" in raw_decision:
        decision = "Researcher"
    elif "DESIGNER" in raw_decision:
        decision = "Designer"
    elif "BACKENDENGINEER" in raw_decision or "BACKEND_ENGINEER" in raw_decision or "BACKEND ENGINEER" in raw_decision:
        decision = "BackendEngineer"
    elif "MLSUPERVISOR" in raw_decision or "ML_SUPERVISOR" in raw_decision or "ML SUPERVISOR" in raw_decision:
        decision = "MLSupervisor"
    elif "ANALYZER" in raw_decision:
        decision = "Analyzer"
    else:
        decision = "Planner"

    return {
        "next_step" : decision
    }
