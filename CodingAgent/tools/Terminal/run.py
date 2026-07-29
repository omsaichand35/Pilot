import subprocess
import time

from langchain_core.tools import tool

from .session import terminal_session
from .models import CommandResult


@tool
def run_command(command: str, timeout: int = 60):
    """
    Execute a terminal command inside the current session.
    """

    start = time.time()

    terminal_session.add_history(command)

    try:

        result = subprocess.run(
            command,
            cwd=terminal_session.cwd,
            env=terminal_session.environment,
            capture_output=True,
            text=True,
            shell=True,
            timeout=timeout
        )

        output = CommandResult(
            success=result.returncode == 0,
            command=command,
            cwd=str(terminal_session.cwd),
            return_code=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
            execution_time=round(time.time() - start, 3)
        )

        terminal_session.last_result = output

        return output.__dict__

    except Exception as e:

        output = CommandResult(
            success=False,
            command=command,
            cwd=str(terminal_session.cwd),
            return_code=-1,
            stdout="",
            stderr=str(e),
            execution_time=round(time.time() - start, 3)
        )

        terminal_session.last_result = output

        return output.__dict__