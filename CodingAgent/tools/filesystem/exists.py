from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def file_exists(path: str) -> bool:
    """
    Check whether a file exists.
    """

    try:
        file_path = Workspace.resolve(path)
        return file_path.exists() and file_path.is_file()
    except Exception:
        return False


@tool
def directory_exists(path: str) -> bool:
    """
    Check whether a directory exists.
    """

    try:
        directory = Workspace.resolve(path)
        return directory.exists() and directory.is_dir()
    except Exception:
        return False
