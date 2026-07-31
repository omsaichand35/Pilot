from langchain_core.messages import AIMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import extract_files_robust, parse_json_from_llm


def _invalid_file_entries(content: str) -> list[str]:
    try:
        payload = parse_json_from_llm(content)
    except Exception:
        return []

    invalid = []
    for key in ("generated_files", "modified_files"):
        entries = payload.get(key, [])
        if not isinstance(entries, list):
            invalid.append(f"{key} must be a list")
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                invalid.append(f"Invalid file entry ignored: {entry!r}")
            elif not entry.get("path") or entry.get("content") is None:
                invalid.append(f"File entry missing path or content: {entry!r}")
    return invalid


def materialize_coder_files(state: CodeState) -> dict:
    """Persist files returned in the Coder JSON before review begins."""
    messages = list(state["messages"])
    coder_message = next(
        (
            message
            for message in reversed(messages)
            if getattr(message, "name", "") == "Coder"
        ),
        messages[-1] if messages else None,
    )

    coder_content = getattr(coder_message, "content", "")
    files = extract_files_robust(coder_content)
    written_files = []
    errors = _invalid_file_entries(coder_content)

    for file_info in files:
        if not isinstance(file_info, dict):
            errors.append(f"Invalid file entry ignored: {file_info!r}")
            continue
        path = file_info.get("path")
        content = file_info.get("content")
        if not path or content is None:
            errors.append(f"File entry missing path or content: {file_info!r}")
            continue

        try:
            file_path = Workspace.resolve(path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")
            written_files.append(str(file_path))
        except Exception as exc:
            errors.append(f"{path}: {exc}")

    if errors and not written_files:
        summary = (
            "Coder returned file paths without full file contents. "
            "Generated and modified files must be objects with path, language, and content. "
            "Send this back to Coder for a complete JSON response.\n"
            + "\n".join(errors)
        )
    elif errors:
        summary = "Materialized files with errors: " + "; ".join(errors)
    elif written_files:
        summary = "Materialized files before review:\n" + "\n".join(written_files)
    else:
        summary = (
            "No generated or modified file content found to materialize. "
            "Coder must return valid JSON with generated_files or modified_files containing "
            "complete file objects: path, language, and content. Progress-only responses are not valid."
        )
        errors.append("No file contents returned by Coder.")

    # Route to FileReviewer when the file-by-file pipeline is active,
    # otherwise fall through to the full Reviewer.
    in_file_pipeline = bool(state.get("current_file") or state.get("file_queue"))
    if errors and not written_files:
        next_step = "Coder"
    elif in_file_pipeline:
        next_step = "FileReviewer"
    else:
        next_step = "Reviewer"

    return {
        "messages": [AIMessage(content=summary, name="FileMaterializer")],
        "next_step": next_step,
    }
