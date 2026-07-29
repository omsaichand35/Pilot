from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def create_file(path: str, content: str):
    """ Creates a new file. """
    try:
        file_path = Workspace.resolve(path)
        if file_path.exists():
            return f"Error: '{file_path}' already exists."
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Created: '{file_path}'"
    except Exception as e:
        return f"Error: Creating file '{path}' failed: {e}"
