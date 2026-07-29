from langchain_core.tools import tool

from .session import terminal_session


@tool
def get_environment():
    """
    Returns environment variables.
    """

    return dict(terminal_session.environment)


@tool
def set_environment(key: str, value: str):
    """
    Sets an environment variable for this session.
    """

    terminal_session.environment[key] = value

    return {
        "success": True
    }