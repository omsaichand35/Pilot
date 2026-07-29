from pathlib import Path
import shutil
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def move_file(source: str, destination: str) -> str:
    """
    Move a file.
    """

    try:
        src = Workspace.resolve(source)
        dst = Workspace.resolve(destination)
        if not src.exists():
            return f"Error: '{source}' does not exist."
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return f"Moved '{source}' to '{destination}'."
    except Exception as e:
        return f"Error: {e}"
