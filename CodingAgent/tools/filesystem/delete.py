from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def delete_file(path: str) -> str:
    """
    Delete a file.
    """

    try:
        file_path = Workspace.resolve(path)
    except Exception as e:
        return f"Error: {e}"

    if not file_path.exists():
        return f"Error: '{path}' does not exist."

    try:
        file_path.unlink()
        return f"Deleted '{path}'."
    except Exception as e:
        return f"Error deleting file: {e}"
