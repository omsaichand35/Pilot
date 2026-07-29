from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def rename_file(old_path: str, new_path: str) -> str:
    """
    Rename a file.
    """

    try:
        old = Workspace.resolve(old_path)
        new = Workspace.resolve(new_path)
        if not old.exists():
            return f"Error: '{old_path}' does not exist."
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
        return f"Renamed '{old_path}' to '{new_path}'."
    except Exception as e:
        return f"Error: {e}"
