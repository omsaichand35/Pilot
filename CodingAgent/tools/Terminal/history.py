from langchain_core.tools import tool

from .session import terminal_session


@tool
def command_history():
    """
    Returns command history.
    """

    return terminal_session.history


@tool
def last_command():
    """
    Returns the result of the last executed terminal command.
    """

    if terminal_session.last_result is None:
        return {}

    return terminal_session.last_result.__dict__