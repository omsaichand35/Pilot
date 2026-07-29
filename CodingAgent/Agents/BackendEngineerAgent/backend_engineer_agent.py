import json

from langchain_core.messages import AIMessage, SystemMessage

from Agents.CodingAgent.Agents.BackendEngineerAgent.backend_engineer_prompt import BACKEND_ENGINEER_SYSTEM_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


def _fallback_backend_contract() -> dict:
    return {
        "status": "BACKEND_DESIGNED",
        "backend_type": "application backend",
        "target_stack": "match the user's requested platform and existing project stack",
        "architecture_goals": [
            "Keep the backend simple, maintainable, and proportional to the requested feature.",
            "Define clear boundaries between API handling, business logic, and persistence.",
            "Provide predictable validation, authorization, and error behavior.",
        ],
        "service_boundaries": [
            {
                "name": "Application service",
                "responsibility": "Coordinate the main backend workflow requested by the user.",
                "inputs": ["validated request data"],
                "outputs": ["domain result or structured error"],
                "notes": "Keep business rules out of route handlers when the stack supports separate modules.",
            }
        ],
        "data_model": [],
        "api_contracts": [],
        "business_rules": [
            "Validate all external input before processing.",
            "Return consistent success and error shapes.",
        ],
        "security": {
            "authentication": "Use the existing project authentication model if one exists; otherwise add only what the task requires.",
            "authorization": ["Check ownership or role permissions before accessing protected data."],
            "input_validation": ["Validate required fields, types, lengths, and allowed values."],
            "secrets": ["Do not hard-code secrets or credentials."],
            "abuse_prevention": ["Avoid unbounded requests, unsafe file paths, and unrestricted external calls."],
        },
        "persistence_strategy": {
            "storage": "Use the existing storage layer; choose the simplest persistence suitable for the requested scope.",
            "migrations": [],
            "transactions": ["Use transactions when multiple dependent writes must succeed or fail together."],
            "backup_or_recovery": "Preserve existing data and avoid destructive schema changes unless explicitly required.",
        },
        "integration_points": [],
        "operational_notes": {
            "logging": ["Log meaningful backend failures without exposing secrets."],
            "monitoring": [],
            "performance": ["Avoid N+1 queries and unbounded scans where persistent data is involved."],
            "reliability": ["Handle expected dependency failures with clear errors."],
        },
        "implementation_guidance": {
            "module_structure": ["routes/controllers", "services", "models/repositories", "tests"],
            "error_handling": ["Use structured errors and appropriate status codes when an API exists."],
            "testing_strategy": ["Cover success, validation failure, auth failure, and persistence edge cases."],
            "platform_notes": ["Follow existing backend framework conventions in the project."],
        },
        "implementation_constraints": [
            "Do not add backend infrastructure that is unnecessary for the requested scope.",
            "Keep API and data contracts stable and explicit for the frontend or caller.",
        ],
        "acceptance_criteria": [
            "The backend contract gives the Coder clear implementation boundaries.",
            "Validation, security, persistence, and failure states are addressed where relevant.",
            "The implementation can be tested through focused backend or integration tests.",
        ],
        "next_agent": "Coder",
    }


def backend_engineer_agent(state: CodeState) -> dict:
    """Create a backend contract before implementation."""
    prompt = SystemMessage(content=BACKEND_ENGINEER_SYSTEM_PROMPT)
    response = safe_llm_invoke(llm, [prompt] + list(state["messages"]))

    try:
        payload = parse_json_from_llm(response.content)
        payload["next_agent"] = "Coder"
    except Exception:
        payload = _fallback_backend_contract()

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="BackendEngineer")],
        "next_step": "Coder",
    }
