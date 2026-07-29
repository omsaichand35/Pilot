from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def read_file(path: str) -> str:
    """ Read and return the contents of a file. """
    try:
        file_path = Workspace.resolve(path)
    except Exception as e:
        return f"Error: {e}"
    if not file_path.exists():
        return f"Error: File {file_path} does not exist."
    if not file_path.is_file():
        return f"Error: File {file_path} is not a file."
    try:
        return file_path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file {file_path}: {e}"
