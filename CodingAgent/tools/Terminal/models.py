from dataclasses import dataclass, field
from typing import Optional
import time


@dataclass
class CommandResult:
    success: bool
    command: str
    cwd: str
    return_code: int
    stdout: str
    stderr: str
    execution_time: float