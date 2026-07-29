import ast
import builtins
import json
import re
import shutil
import subprocess
import sys
import time
from difflib import get_close_matches
from pathlib import Path

from langchain_core.messages import AIMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.tools.Terminal.session import terminal_session
from Agents.CodingAgent.tools.workspace import Workspace


SKIP_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}

ENTRYPOINT_NAMES = ("main.py", "app.py", "manage.py")
PYTHON_RUNTIME_SKIP_NAMES = {"__init__.py", "setup.py"}
BUILTIN_NAMES = set(dir(builtins))
FS_MARKER = "__ANALYZER_FILESYSTEM_SCAN__"
TERMINAL_MARKER = "__ANALYZER_TERMINAL_CHECKS__"
PROJECT_HINT_STOP_WORDS = {
    "analyze",
    "analyse",
    "debug",
    "inspect",
    "the",
    "from",
    "workspace",
    "project",
    "folder",
    "code",
    "files",
    "runtime",
    "syntax",
}


def _latest_user_text(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            return str(getattr(message, "content", ""))
    return ""


def _requested_project_root(state: CodeState) -> Path:
    text = _latest_user_text(state)
    lowered = text.lower()
    project_dirs = sorted(
        [path for path in Workspace.PROJECTS_DIR.iterdir() if path.is_dir()],
        key=lambda path: len(path.name),
        reverse=True,
    )

    for project_dir in project_dirs:
        if project_dir.name.lower() in lowered:
            Workspace.current_project = project_dir.name
            return project_dir

    tokens = [
        token
        for token in re.findall(r"[a-zA-Z0-9_-]+", lowered)
        if token not in PROJECT_HINT_STOP_WORDS and len(token) >= 3
    ]
    project_names = {project_dir.name.lower(): project_dir for project_dir in project_dirs}
    for token in tokens:
        matches = get_close_matches(token, project_names.keys(), n=1, cutoff=0.78)
        if matches:
            project_dir = project_names[matches[0]]
            Workspace.current_project = project_dir.name
            return project_dir

    for match in re.findall(r"['\"]([^'\"]+)['\"]", text):
        path = Path(match)
        if not path.is_absolute():
            path = Workspace.PROJECTS_DIR / match
        try:
            resolved = path.resolve()
            projects_root = Workspace.PROJECTS_DIR.resolve()
            if resolved.exists() and resolved.is_dir() and (
                resolved == projects_root or projects_root in resolved.parents
            ):
                if resolved.parent == projects_root:
                    Workspace.current_project = resolved.name
                return resolved
        except OSError:
            continue

    return Workspace.get_project_root()


def _project_files(root: Path) -> list[Path]:
    files = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return sorted(files)


def _relative(root: Path, path: Path) -> str:
    return str(path.relative_to(root)).replace("\\", "/")


def _discover_runtime_commands(root: Path, files: list[Path]) -> list[list[str]]:
    candidates = []
    seen = set()
    for name in ENTRYPOINT_NAMES:
        path = root / name
        if path.exists() and not _is_interactive_python_file(path):
            relative = _relative(root, path)
            candidates.append([sys.executable, relative])
            seen.add(relative)

    src_main = root / "src" / "main.py"
    if src_main.exists() and not _is_interactive_python_file(src_main):
        relative = _relative(root, src_main)
        candidates.append([sys.executable, relative])
        seen.add(relative)

    for path in files:
        if path.suffix != ".py" or path.name in PYTHON_RUNTIME_SKIP_NAMES or _is_interactive_python_file(path):
            continue
        relative = _relative(root, path)
        if relative in seen or relative.startswith("tests/"):
            continue
        candidates.append([sys.executable, relative])
        seen.add(relative)

    return candidates[:8]


def _is_interactive_python_file(path: Path) -> bool:
    try:
        content = path.read_text(encoding="utf-8").lower()
    except Exception:
        return False

    interactive_markers = (
        "tkinter",
        ".mainloop(",
        "pygame",
        "streamlit",
        "flask",
        "uvicorn",
        "http.server",
    )
    return any(marker in content for marker in interactive_markers)


def _shell_command(args: list[str]) -> str:
    return subprocess.list2cmdline(args)


def _terminal_commands(root: Path, files: list[Path], run_runtime: bool = True) -> list[str]:
    commands = []
    if any(path.suffix == ".py" for path in files):
        commands.append(_shell_command([sys.executable, "-m", "compileall", "-q", "."]))

    node = shutil.which("node")
    if node:
        for path in files:
            if path.suffix == ".js":
                commands.append(_shell_command([node, "--check", _relative(root, path)]))

    for path in files:
        if path.suffix == ".json":
            commands.append(_shell_command([sys.executable, "-m", "json.tool", _relative(root, path)]))

    if run_runtime:
        commands.extend(_shell_command(command) for command in _discover_runtime_commands(root, files))

    if not commands:
        commands.append(_shell_command([sys.executable, "-c", "print('No syntax/runtime commands discovered')"]))

    return commands[:10]


def _last_analyzer_content(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") == "Analyzer":
            return str(getattr(message, "content", ""))
    return ""


def _messages_after_last_analyzer(state: CodeState) -> list:
    messages = list(state["messages"])
    for index in range(len(messages) - 1, -1, -1):
        if getattr(messages[index], "name", "") == "Analyzer":
            return messages[index + 1:]
    return []


def _parse_tool_payload(content: str) -> dict:
    if not content:
        return {}
    try:
        return json.loads(content)
    except Exception:
        return {"success": True, "stdout": content, "stderr": "", "return_code": 0}


def _terminal_results(state: CodeState) -> list[dict]:
    results = []
    for message in _messages_after_last_analyzer(state):
        payload = _parse_tool_payload(str(getattr(message, "content", "")))
        if "command" in payload or "return_code" in payload:
            results.append({
                "type": "terminal_check",
                "file": "",
                "command": payload.get("command", ""),
                "success": bool(payload.get("success")),
                "return_code": payload.get("return_code", -1),
                "stdout": payload.get("stdout", ""),
                "stderr": payload.get("stderr", ""),
                "execution_time": payload.get("execution_time", 0),
            })
    return results


def _attach_affected_files(root: Path, files: list[Path], results: list[dict]) -> list[dict]:
    for result in results:
        haystack = f"{result.get('command', '')}\n{result.get('stdout', '')}\n{result.get('stderr', '')}"
        for path in files:
            relative = _relative(root, path)
            if relative in haystack or str(path) in haystack:
                result["file"] = relative
                break
    return results


def _assigned_names(node: ast.AST) -> set[str]:
    names = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Param)):
            names.add(child.id)
        elif isinstance(child, ast.arg):
            names.add(child.arg)
        elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(child.name)
        elif isinstance(child, ast.ExceptHandler) and child.name:
            names.add(child.name)
        elif isinstance(child, ast.Import):
            for alias in child.names:
                names.add((alias.asname or alias.name.split(".")[0]))
        elif isinstance(child, ast.ImportFrom):
            for alias in child.names:
                names.add(alias.asname or alias.name)
    return names


def _module_defined_names(tree: ast.AST) -> set[str]:
    names = set()
    for node in getattr(tree, "body", []):
        names.update(_assigned_names(node))
    return names


def _undefined_name_checks(root: Path, files: list[Path]) -> list[dict]:
    findings = []
    for path in files:
        if path.suffix != ".py":
            continue
        relative = _relative(root, path)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            continue

        module_names = _module_defined_names(tree) | BUILTIN_NAMES
        scopes = [tree] + [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
        ]
        reported = set()

        for scope in scopes:
            scope_names = module_names | _assigned_names(scope)
            for node in ast.walk(scope):
                if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load):
                    continue
                if node.id in scope_names or node.id in reported:
                    continue
                reported.add(node.id)
                findings.append({
                    "type": "static_check",
                    "file": relative,
                    "command": f"static undefined-name analysis {relative}",
                    "success": False,
                    "return_code": 1,
                    "stdout": "",
                    "stderr": f"Possible undefined name `{node.id}` at {relative}:{node.lineno}.",
                    "execution_time": 0,
                })
    return findings


def _build_tasks(failures: list[dict]) -> list[dict]:
    tasks = []
    for index, failure in enumerate(failures, start=1):
        category = "Fix syntax error" if failure["type"] == "syntax_error" else "Fix runtime error"
        tasks.append({
            "id": index,
            "title": category,
            "target": [failure["file"]],
            "description": (
                f"Investigate `{failure['command']}`. "
                f"Return code: {failure['return_code']}. "
                f"Error output: {failure['stderr'] or failure['stdout']}"
            ),
            "priority": "HIGH",
        })
    return tasks

def analysis_agent(state: CodeState) -> dict:
    """Analyze the active project folder through filesystem and terminal tool nodes."""
    root = _requested_project_root(state)
    terminal_session.cwd = root
    stage = _last_analyzer_content(state)

    if FS_MARKER not in stage and TERMINAL_MARKER not in stage:
        return {
            "messages": [AIMessage(
                content=FS_MARKER,
                name="Analyzer",
                tool_calls=[{
                    "name": "list_directory",
                    "args": {"path": "."},
                    "id": "analyzer_filesystem_scan",
                }],
            )],
            "next_step": "Analyzer",
        }

    files = _project_files(root)
    static_results = _undefined_name_checks(root, files)

    if FS_MARKER in stage:
        run_runtime = not static_results
        tool_calls = [
            {
                "name": "run_command",
                "args": {"command": command, "timeout": 3},
                "id": f"analyzer_terminal_check_{index}",
            }
            for index, command in enumerate(_terminal_commands(root, files, run_runtime=run_runtime), start=1)
        ]
        return {
            "messages": [AIMessage(
                content=TERMINAL_MARKER,
                name="Analyzer",
                tool_calls=tool_calls,
            )],
            "next_step": "Analyzer",
        }

    runtime_results = _attach_affected_files(root, files, _terminal_results(state))
    failures = static_results + [result for result in runtime_results if not result["success"]]
    next_agent = "Coder" if failures else "FINISH"

    payload = {
        "status": "FAILED" if failures else "ANALYZED",
        "summary": (
            f"Analyzed {len(files)} files in {root}. "
            f"Found {len(failures)} syntax/runtime issue(s)."
        ),
        "project_root": str(root),
        "files_analyzed": [_relative(root, path) for path in files],
        "syntax_checks": [
            result
            for result in runtime_results
            if "compileall" in result["command"] or "node" in result["command"] or "json.tool" in result["command"]
        ],
        "static_checks": static_results,
        "runtime_checks": runtime_results,
        "root_cause": [
            {
                "category": "Syntax Error" if failure["type"] == "syntax_error" else "Runtime Error",
                "description": failure["stderr"] or failure["stdout"] or "Command failed without output.",
                "evidence": [
                    f"Command: {failure['command']}",
                    f"Return code: {failure['return_code']}",
                ],
            }
            for failure in failures
        ],
        "affected_files": sorted({failure["file"] for failure in failures}),
        "tasks": _build_tasks(failures),
        "confidence": 0.95,
        "next_agent": next_agent,
    }

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="Analyzer")],
        "next_step": next_agent,
    }
