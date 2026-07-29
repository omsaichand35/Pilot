import json
import re
import subprocess
import sys
import time
from pathlib import Path

from langchain_core.messages import AIMessage

from Agents.CodingAgent.Agents.AnalysisAgent.analysis_agent import (
    _is_interactive_python_file,
    _project_files,
    _requested_project_root,
    _relative,
)
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.tools.Terminal.session import terminal_session
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


SERVER_COMMAND_MARKERS = (
    "http.server",
    "npm run dev",
    "npm start",
    "flask run",
    "uvicorn",
    "streamlit run",
)


def _latest_review_command(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") != "Reviewer":
            continue
        data = parse_json_from_llm(getattr(message, "content", ""))
        return str(data.get("command", "")).strip()
    return ""


def _latest_user_text(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            return str(getattr(message, "content", ""))
    return ""


def _is_server_command(command: str) -> bool:
    normalized = command.lower()
    return any(marker in normalized for marker in SERVER_COMMAND_MARKERS)


def _wants_launch(prompt: str) -> bool:
    lowered = prompt.lower()
    return bool(re.search(r"\b(launch|start|open)\b", lowered))


def _has_runnable_code(project_root: Path) -> bool:
    return any(path.suffix in {".py", ".js", ".html"} for path in _project_files(project_root))


def _project_matches_prompt(project_root: Path, prompt: str) -> int:
    lowered = prompt.lower()
    name = project_root.name.lower()
    score = 0

    if name in lowered:
        score += 20

    for token in name.replace("-", " ").replace("_", " ").split():
        if len(token) >= 3 and token in lowered:
            score += 5

    files = _project_files(project_root)
    if any(path.suffix == ".py" for path in files):
        score += 1

    if "tkinter" in lowered:
        if "tkinter" in name:
            score += 10
        for path in files:
            if path.suffix != ".py":
                continue
            try:
                if "tkinter" in path.read_text(encoding="utf-8", errors="ignore").lower():
                    score += 10
                    break
            except Exception:
                continue

    if "calculator" in lowered and "calculator" in name:
        score += 8

    if "web" in lowered or "html" in lowered:
        if any(path.name == "index.html" for path in files):
            score += 6

    return score


def _resolve_direct_project(state: CodeState) -> Path:
    prompt = _latest_user_text(state)
    requested_root = _requested_project_root(state)
    current_root = Workspace.get_project_root()

    if requested_root != current_root or _has_runnable_code(requested_root):
        return requested_root

    candidates = []
    for project_dir in Workspace.PROJECTS_DIR.iterdir():
        if not project_dir.is_dir():
            continue
        score = _project_matches_prompt(project_dir, prompt)
        if score > 1:
            candidates.append((score, project_dir))

    if candidates:
        candidates.sort(key=lambda item: (item[0], len(item[1].name)), reverse=True)
        selected = candidates[0][1]
        Workspace.current_project = selected.name
        return selected

    return requested_root


def _direct_execution_commands(project_root: Path, launch_interactive: bool = False) -> tuple[list[str], list[str]]:
    files = _project_files(project_root)
    commands = []
    skipped = []

    if any(path.suffix == ".py" for path in files):
        commands.append(subprocess.list2cmdline([sys.executable, "-m", "compileall", "-q", "."]))

    # Build entrypoint candidates: well-known names first, then all .py files in src/
    entrypoints: list[Path] = [
        project_root / "main.py",
        project_root / "app.py",
        project_root / "manage.py",
        project_root / "src" / "main.py",
    ]
    # Include every Python file under src/ (covers e.g. src/calculator.py)
    entrypoints.extend(path for path in files if path.suffix == ".py" and path.parent.name == "src")
    # Also include any top-level .py file that isn't a well-known support file
    _support = {"__init__.py", "setup.py", "conftest.py"}
    entrypoints.extend(
        path for path in files
        if path.suffix == ".py"
        and path.parent == project_root
        and path.name not in _support
        and path not in entrypoints
    )

    seen: set[Path] = set()
    for path in entrypoints:
        if not path.exists() or path in seen:
            continue
        seen.add(path)
        relative = _relative(project_root, path)
        if _is_interactive_python_file(path):
            if launch_interactive:
                # Use a detached launch so the GUI window actually opens
                commands.append(subprocess.list2cmdline([sys.executable, relative]))
            else:
                skipped.append(
                    f"Skipped interactive runtime launch for {relative}; compile check was used instead."
                )
        else:
            commands.append(subprocess.list2cmdline([sys.executable, relative]))

    return commands[:8], skipped


def _execution_discovery(project_root: Path, commands: list[str], skipped: list[str]) -> dict:
    files = _project_files(project_root)
    runnable_files = [
        _relative(project_root, path)
        for path in files
        if path.suffix in {".py", ".js", ".html"} or path.name in {"package.json", "pyproject.toml"}
    ]
    return {
        "selected_project": project_root.name,
        "project_root": str(project_root),
        "files_found": [_relative(project_root, path) for path in files],
        "runnable_files": runnable_files,
        "planned_commands": commands,
        "skipped": skipped,
    }


def _run_one(command: str, project_root: Path, timeout: int) -> dict:
    start = time.time()
    terminal_session.add_history(command)
    try:
        result = subprocess.run(
            command,
            cwd=project_root,
            env=terminal_session.environment,
            capture_output=True,
            text=True,
            shell=True,
            timeout=timeout,
        )
        return {
            "success": result.returncode == 0,
            "command": command,
            "cwd": str(project_root),
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "execution_time": round(time.time() - start, 3),
        }
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")
        server_command = _is_server_command(command)
        return {
            "success": server_command,
            "command": command,
            "cwd": str(project_root),
            "return_code": 0 if server_command else -1,
            "stdout": stdout,
            "stderr": stderr if not server_command else stderr or "Server command stayed running during verification timeout.",
            "execution_time": round(time.time() - start, 3),
        }
    except Exception as exc:
        return {
            "success": False,
            "command": command,
            "cwd": str(project_root),
            "return_code": -1,
            "stdout": "",
            "stderr": str(exc),
            "execution_time": round(time.time() - start, 3),
        }


def _launch_one(command: str, project_root: Path) -> dict:
    start = time.time()
    terminal_session.add_history(command)
    try:
        popen_kwargs = {"start_new_session": True}
        if sys.platform == "win32":
            popen_kwargs = {
                "creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            }
        process = subprocess.Popen(
            command,
            cwd=project_root,
            env=terminal_session.environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=True,
            close_fds=True,
            **popen_kwargs,
        )
        time.sleep(0.5)
        return_code = process.poll()
        return {
            "success": return_code is None or return_code == 0,
            "command": command,
            "cwd": str(project_root),
            "pid": process.pid,
            "return_code": 0 if return_code is None else return_code,
            "stdout": "",
            "stderr": "" if return_code is None or return_code == 0 else "Process exited immediately after launch.",
            "execution_time": round(time.time() - start, 3),
            "launched": return_code is None,
        }
    except Exception as exc:
        return {
            "success": False,
            "command": command,
            "cwd": str(project_root),
            "pid": None,
            "return_code": -1,
            "stdout": "",
            "stderr": str(exc),
            "execution_time": round(time.time() - start, 3),
            "launched": False,
        }


def executor_agent(state: CodeState) -> dict:
    """Run the exact reviewed command, or derive safe commands for direct run requests."""
    command = _latest_review_command(state)
    direct_request = bool(_latest_user_text(state)) and not command
    user_text = _latest_user_text(state)
    launch_interactive = direct_request and _wants_launch(user_text)
    project_root = _resolve_direct_project(state) if direct_request else Workspace.get_project_root()
    terminal_session.cwd = project_root

    if not command:
        commands, skipped = _direct_execution_commands(project_root, launch_interactive=launch_interactive)
        discovery = _execution_discovery(project_root, commands, skipped)
        if not commands:
            payload = {
                "status": "FAILED",
                "executed_commands": [],
                "working_directory": str(project_root),
                "artifacts": [],
                "discovery": discovery,
                "skipped": skipped,
                "execution": {
                    "success": False,
                    "command": "",
                    "cwd": str(project_root),
                    "return_code": 1,
                    "stdout": "",
                    "stderr": "No runnable command discovered after inspecting the selected project.",
                    "execution_time": 0,
                },
                "next_agent": "Reviewer",
            }
            return {"messages": [AIMessage(content=json.dumps(payload), name="Executor")]}

        if launch_interactive:
            compile_commands = [item for item in commands if "compileall" in item]
            launch_commands = [item for item in commands if "compileall" not in item]
            results = [_run_one(item, project_root, timeout=5) for item in compile_commands]
            results.extend(_launch_one(item, project_root) for item in launch_commands[:1])
        else:
            results = [_run_one(item, project_root, timeout=5) for item in commands]
        failures = [result for result in results if not result["success"]]
        execution = failures[0] if failures else results[-1]
        payload = {
            "status": "FAILED" if failures else "SUCCESS",
            "executed_commands": [result["command"] for result in results],
            "working_directory": str(project_root),
            "artifacts": [],
            "discovery": discovery,
            "skipped": skipped,
            "execution": execution,
            "next_agent": "Reviewer" if failures else "FINISH",
        }
        return {"messages": [AIMessage(content=json.dumps(payload), name="Executor")]}

    start = time.time()
    timeout = 5 if _is_server_command(command) else 60
    terminal_session.add_history(command)

    try:
        result = subprocess.run(
            command,
            cwd=project_root,
            env=terminal_session.environment,
            capture_output=True,
            text=True,
            shell=True,
            timeout=timeout,
        )
        execution = {
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "execution_time": round(time.time() - start, 3),
        }
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")
        server_command = _is_server_command(command)
        execution = {
            "success": server_command,
            "return_code": 0 if server_command else -1,
            "stdout": stdout,
            "stderr": stderr if not server_command else stderr or "Server command stayed running during verification timeout.",
            "execution_time": round(time.time() - start, 3),
        }
    except Exception as exc:
        execution = {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": str(exc),
            "execution_time": round(time.time() - start, 3),
        }

    payload = {
        "status": "SUCCESS" if execution["success"] else "FAILED",
        "executed_commands": [command],
        "working_directory": str(project_root),
        "artifacts": [],
        "execution": execution,
        "next_agent": "FINISH" if execution["success"] else "Reviewer",
    }

    return {
        "messages": [AIMessage(content=json.dumps(payload), name="Executor")],
    }
