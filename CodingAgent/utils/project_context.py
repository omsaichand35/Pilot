from pathlib import Path

from langchain_core.messages import HumanMessage

from Agents.CodingAgent.tools.workspace import Workspace


SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".pytest_cache"}
TEXT_EXTENSIONS = {
    ".css",
    ".html",
    ".js",
    ".json",
    ".md",
    ".py",
    ".txt",
    ".yml",
    ".yaml",
}


def _is_text_file(path: Path) -> bool:
    return path.suffix.lower() in TEXT_EXTENSIONS


def _safe_relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def snapshot_project(
    target_paths: list[str] | None = None,
    max_tree_entries: int = 160,
    max_files: int = 24,
    max_chars_per_file: int = 3000,
) -> dict:
    """Return a compact snapshot of the active project for downstream agents."""

    root = Workspace.get_project_root()
    target_paths = target_paths or []
    target_set = {path.replace("\\", "/") for path in target_paths}

    tree_entries = []
    file_paths = []

    for path in sorted(root.rglob("*")):
        rel = _safe_relative(path, root)
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue

        marker = f"{rel}/" if path.is_dir() else rel
        if len(tree_entries) < max_tree_entries:
            tree_entries.append(marker)

        if path.is_file() and _is_text_file(path):
            file_paths.append(rel)

    prioritized = []
    for rel in file_paths:
        if rel in target_set:
            prioritized.append(rel)
    for rel in file_paths:
        if rel not in prioritized:
            prioritized.append(rel)

    files = []
    for rel in prioritized[:max_files]:
        file_path = root / rel
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        truncated = len(content) > max_chars_per_file
        files.append({
            "path": rel,
            "chars": len(content),
            "truncated": truncated,
            "content": content[:max_chars_per_file],
        })

    return {
        "project": Workspace.current_project,
        "root": str(root),
        "tree_truncated": len(tree_entries) >= max_tree_entries,
        "tree": tree_entries,
        "files": files,
    }


def project_context_message(target_paths: list[str] | None = None) -> HumanMessage:
    snapshot = snapshot_project(target_paths=target_paths)
    sections = [
        "Existing project context for this phase.",
        f"Project: {snapshot['project']}",
        "Folder tree:",
        "\n".join(snapshot["tree"]) or "(empty project)",
    ]

    if snapshot["tree_truncated"]:
        sections.append("(Folder tree truncated.)")

    file_sections = []
    for file_info in snapshot["files"]:
        suffix = " (truncated)" if file_info["truncated"] else ""
        file_sections.append(
            f"File: {file_info['path']} [{file_info['chars']} chars]{suffix}\n"
            f"{file_info['content']}"
        )

    if file_sections:
        sections.append("Relevant existing file contents:")
        sections.append("\n\n---\n\n".join(file_sections))

    return HumanMessage(content="\n\n".join(sections))
