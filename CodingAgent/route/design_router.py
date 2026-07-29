import re
from typing import Literal

from Agents.CodingAgent.State.code_state import CodeState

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

EXPLICIT_BACKEND_KEYWORDS = {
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
    "crud",
    "webhook",
    "queue",
    "worker",
    "business logic",
}

FRONTEND_LOCAL_PERSISTENCE = {
    "localstorage",
    "local storage",
    "indexeddb",
    "browser storage",
    "client-side storage",
    "offline pwa",
}


def _contains_term(text: str, term: str) -> bool:
    if " " in term or "-" in term:
        return term in text
    return re.search(rf"\b{re.escape(term)}\b", text) is not None


def _contains_any(text: str, terms: set[str]) -> bool:
    return any(_contains_term(text, term) for term in terms)


def _needs_backend_design(state: CodeState) -> bool:
    haystack = " ".join(str(getattr(message, "content", "")) for message in state["messages"]).lower()
    if _contains_any(haystack, EXPLICIT_BACKEND_KEYWORDS):
        return True
    if _contains_any(haystack, FRONTEND_LOCAL_PERSISTENCE):
        return False
    return _contains_any(haystack, BACKEND_KEYWORDS)


def design_router(state: CodeState) -> Literal["BackendEngineer", "Coder"]:
    """Designer hands UI-only work to Coder and full-stack work to Backend Engineer first."""
    if _needs_backend_design(state):
        return "BackendEngineer"
    return "Coder"
