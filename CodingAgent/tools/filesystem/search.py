from pathlib import Path
from langchain_core.tools import tool

from Agents.CodingAgent.tools.workspace import Workspace


@tool
def search_files(root: str, filename: str) -> list[str]:
    """
    Search for files by name.
    """

    try:
        root_path = Workspace.resolve(root)
    except Exception as e:
        return [f"Error: {e}"]

    matches = []

    for file in root_path.rglob("*"):
        if filename.lower() in file.name.lower():
            matches.append(str(file))

    return matches


@tool
def search_text(root: str, text: str) -> list[str]:
    """
    Search text across project files.
    """

    try:
        root_path = Workspace.resolve(root)
    except Exception as e:
        return [f"Error: {e}"]

    matches = []

    for file in root_path.rglob("*"):

        if not file.is_file():
            continue

        try:
            content = file.read_text(encoding="utf-8")

            if text in content:
                matches.append(str(file))

        except Exception:
            pass

    return matches
