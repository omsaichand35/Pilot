from langchain_core.tools import tool

from .session import terminal_session


@tool
def current_directory():
    """
    Returns the current working directory.
    """

    return {
        "cwd": str(terminal_session.cwd)
    }


@tool
def change_directory(path: str):
    """
    Changes the current working directory.
    """

    try:

        terminal_session.change_directory(path)

        return {
            "success": True,
            "cwd": str(terminal_session.cwd)
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }