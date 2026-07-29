from pathlib import Path
import os


class TerminalSession:
    """
    Maintains the state of the terminal across tool calls.
    """

    def __init__(self):
        self.cwd = Path.cwd()
        self.environment = os.environ.copy()
        self.history = [
            {
                "command": "...",
                "cwd": "...",
                "timestamp": "...",
                "return_code": 0
            }
        ]
        self.last_result = None

    def change_directory(self, path: str):

        new_path = (self.cwd / path).resolve()

        if not new_path.exists():
            raise FileNotFoundError(path)

        if not new_path.is_dir():
            raise NotADirectoryError(path)

        self.cwd = new_path

    def add_history(self, command: str):
        self.history.append(command)


terminal_session = TerminalSession()