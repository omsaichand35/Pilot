from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.Agents.PlanAgent.plan_prompt import PLANNER_SYSTEM_PROMPT
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm

UI_KEYWORDS = {
    "ui",
    "ux",
    "design",
    "interface",
    "screen",
    "page",
    "website",
    "webapp",
    "web app",
    "mobile",
    "desktop",
    "responsive",
    "css",
    "html",
    "vanilla js",
    "javascript",
    "frontend",
    "front-end",
    "portfolio",
    "dashboard",
    "landing",
    "app",
}

BACKEND_KEYWORDS = {
    "api",
    "backend",
    "back-end",
    "server",
    "database",
    "db",
    "schema",
    "migration",
    "endpoint",
    "route",
    "rest",
    "graphql",
    "auth",
    "authentication",
    "authorization",
    "login",
    "signup",
    "session",
    "jwt",
    "permission",
    "roles",
    "storage",
    "persist",
    "persistence",
    "crud",
    "webhook",
    "integration",
    "queue",
    "worker",
    "job",
    "cache",
    "service",
    "business logic",
}

ML_INTENT_KEYWORDS = {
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
}

ML_DATA_KEYWORDS = {
    "dataset",
    "data set",
    "csv",
    "xlsx",
    "parquet",
    "target column",
    "label column",
    "problem statement",
}


def _latest_user_text(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            return str(getattr(message, "content", ""))
    return ""


def _needs_design(state: CodeState, plan_data: dict) -> bool:
    haystack = " ".join([
        _latest_user_text(state),
        str(plan_data.get("objective", "")),
        str(plan_data.get("project", {})),
        str(plan_data.get("files", [])),
        str(plan_data.get("workflow", [])),
    ]).lower()
    return any(keyword in haystack for keyword in UI_KEYWORDS)


def _needs_backend_design(state: CodeState, plan_data: dict) -> bool:
    haystack = " ".join([
        _latest_user_text(state),
        str(plan_data.get("objective", "")),
        str(plan_data.get("project", {})),
        str(plan_data.get("files", [])),
        str(plan_data.get("workflow", [])),
        str(plan_data.get("dependencies", [])),
    ]).lower()
    return any(keyword in haystack for keyword in BACKEND_KEYWORDS)


def _needs_ml_supervision(state: CodeState, plan_data: dict) -> bool:
    haystack = " ".join([
        _latest_user_text(state),
        str(plan_data.get("objective", "")),
        str(plan_data.get("project", {})),
        str(plan_data.get("files", [])),
        str(plan_data.get("workflow", [])),
        str(plan_data.get("dependencies", [])),
    ]).lower()
    has_ml_intent = any(keyword in haystack for keyword in ML_INTENT_KEYWORDS)
    has_data_context = any(keyword in haystack for keyword in ML_DATA_KEYWORDS)
    return has_ml_intent and has_data_context


def planner_agent(state: CodeState) -> dict:
    """ This agent plans the project and applies the declarative blueprint to Workspace. """
    prompt = SystemMessage(content = PLANNER_SYSTEM_PROMPT)
    response = safe_llm_invoke(llm, [prompt] + list(state["messages"]))
    next_step = "Coder"

    try:
        plan_data = parse_json_from_llm(response.content)

        proj_name = plan_data.get("project", {}).get("name") if isinstance(plan_data.get("project"), dict) else None
        if proj_name and proj_name != Workspace.current_project:
            Workspace.create_project(proj_name)

        structure = plan_data.get("structure") or plan_data.get("artifacts")
        if structure:
            Workspace.apply_blueprint(structure)

        if _needs_ml_supervision(state, plan_data):
            next_step = "MLSupervisor"
        elif _needs_design(state, plan_data):
            next_step = "Designer"
        elif _needs_backend_design(state, plan_data):
            next_step = "BackendEngineer"
        else:
            next_step = "Coder"
    except Exception as e:
        print(f"[Planner] Blueprint application notice: {e}")

    return {
        "messages": [AIMessage(content=response.content, name="Planner")],
        "next_step": next_step
    }
