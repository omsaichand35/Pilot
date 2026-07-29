from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def list_directory(path: str = ".") -> list[str]:
    """
    List files and folders inside a directory.
    """

    try:
        directory = Workspace.resolve(path)
    except Exception as e:
        return [f"Error: {e}"]

    if not directory.exists():
        return [f"Error: '{path}' does not exist."]

    if not directory.is_dir():
        return [f"Error: '{path}' is not a directory."]

    return sorted([item.name for item in directory.iterdir()])


@tool
def create_directory(path: str) -> str:
    """
    Create a directory.
    """

    try:
        directory = Workspace.resolve(path)
        directory.mkdir(parents=True, exist_ok=True)
        return f"Created directory '{Workspace.normalize_relative_path(path)}'."
    except Exception as e:
        return f"Error: {e}"
