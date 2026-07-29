import json
import shutil
import subprocess
import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from Agents.CodingAgent.Agents.ExecuteAgent.executor_agent import executor_agent, _wants_launch
from Agents.CodingAgent.tools.Terminal.session import terminal_session
from Agents.CodingAgent.tools.workspace import Workspace


class TestExecutorAgent(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.project_name = "_TestExecutorProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        Workspace.create_project(self.project_name)

    def tearDown(self):
        terminal_session.cwd = Workspace.ROOT
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        private_tkinter = Workspace.PROJECTS_DIR / "_TestTkinter Calculator"
        if private_tkinter.exists():
            shutil.rmtree(private_tkinter)

    @patch("Agents.CodingAgent.Agents.ExecuteAgent.executor_agent.subprocess.run")
    def test_runs_exact_reviewer_command_in_project_root(self, mock_run):
        mock_run.return_value = subprocess.CompletedProcess(
            args="python app.py",
            returncode=0,
            stdout="ok",
            stderr="",
        )
        reviewer_output = """{
            "status": "PASS",
            "command": "python app.py",
            "next_agent": "Executor"
        }"""
        state = {
            "messages": [AIMessage(content=reviewer_output, name="Reviewer")],
            "next_step": "Executor",
        }

        result = executor_agent(state)
        payload = json.loads(result["messages"][0].content)

        mock_run.assert_called_once()
        self.assertEqual(mock_run.call_args.args[0], "python app.py")
        self.assertEqual(mock_run.call_args.kwargs["cwd"], self.project_dir)
        self.assertEqual(payload["status"], "SUCCESS")
        self.assertEqual(payload["executed_commands"], ["python app.py"])
        self.assertEqual(payload["working_directory"], str(self.project_dir))
        self.assertEqual(payload["next_agent"], "FINISH")

    @patch("Agents.CodingAgent.Agents.ExecuteAgent.executor_agent.subprocess.run")
    def test_server_command_timeout_counts_as_started(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="python -m http.server 8000",
            timeout=5,
            output="",
            stderr="",
        )
        reviewer_output = """{
            "status": "PASS",
            "command": "python -m http.server 8000",
            "next_agent": "Executor"
        }"""
        state = {
            "messages": [AIMessage(content=reviewer_output, name="Reviewer")],
            "next_step": "Executor",
        }

        result = executor_agent(state)
        payload = json.loads(result["messages"][0].content)

        self.assertEqual(payload["status"], "SUCCESS")
        self.assertEqual(payload["execution"]["return_code"], 0)
        self.assertEqual(payload["next_agent"], "FINISH")

    def test_launch_intent_uses_whole_words(self):
        self.assertFalse(_wants_launch("Run the codes in the _TestTkinter Calculator project."))
        self.assertTrue(_wants_launch("Launch the tkinter Calculator."))

    def test_direct_run_resolves_requested_project_and_skips_gui_launch(self):
        tkinter_project = Workspace.PROJECTS_DIR / "_TestTkinter Calculator"
        if tkinter_project.exists():
            shutil.rmtree(tkinter_project)
        tkinter_project.mkdir(parents=True)
        try:
            src = tkinter_project / "src"
            src.mkdir()
            (src / "calculator.py").write_text(
                "import tkinter as tk\n"
                "def main():\n"
                "    root = tk.Tk()\n"
                "    root.mainloop()\n",
                encoding="utf-8",
            )
            state = {
                "messages": [HumanMessage(content="Run the codes in the _TestTkinter Calculator project.")],
                "next_step": "Executor",
            }

            result = executor_agent(state)
            payload = json.loads(result["messages"][0].content)

            self.assertEqual(payload["status"], "SUCCESS")
            self.assertEqual(payload["working_directory"], str(tkinter_project))
            self.assertTrue(any("compileall" in command for command in payload["executed_commands"]))
            self.assertFalse(any("src/calculator.py" in command for command in payload["executed_commands"]))
            self.assertTrue(payload["skipped"])
        finally:
            if tkinter_project.exists():
                shutil.rmtree(tkinter_project)

    @patch("Agents.CodingAgent.Agents.ExecuteAgent.executor_agent._launch_one")
    def test_direct_launch_tkinter_code_discovers_project_by_content(self, mock_launch):
        mock_launch.return_value = {
            "success": True,
            "command": "python src/calculator.py",
            "cwd": "",
            "pid": 1234,
            "return_code": 0,
            "stdout": "",
            "stderr": "",
            "execution_time": 0.1,
            "launched": True,
        }
        tkinter_project = Workspace.PROJECTS_DIR / "_TestTkinter Calculator"
        if tkinter_project.exists():
            shutil.rmtree(tkinter_project)
        tkinter_project.mkdir(parents=True)
        try:
            src = tkinter_project / "src"
            src.mkdir()
            (src / "calculator.py").write_text(
                "import tkinter as tk\n"
                "def main():\n"
                "    root = tk.Tk()\n"
                "    root.mainloop()\n",
                encoding="utf-8",
            )
            Workspace.open_project(self.project_name)
            state = {
                "messages": [HumanMessage(content="Launch the tkinter code.")],
                "next_step": "Executor",
            }

            result = executor_agent(state)
            payload = json.loads(result["messages"][0].content)

            self.assertEqual(payload["status"], "SUCCESS")
            self.assertIn("Tkinter Calculator", payload["discovery"]["selected_project"])
            self.assertIn("src/calculator.py", payload["discovery"]["runnable_files"])
            self.assertTrue(any("compileall" in command for command in payload["executed_commands"]))
            self.assertTrue(any("src/calculator.py" in command for command in payload["executed_commands"]))
        finally:
            if tkinter_project.exists():
                shutil.rmtree(tkinter_project)

    def test_direct_run_without_runnable_code_fails_with_discovery(self):
        state = {
            "messages": [HumanMessage(content="Run this project code.")],
            "next_step": "Executor",
        }

        result = executor_agent(state)
        payload = json.loads(result["messages"][0].content)

        self.assertEqual(payload["status"], "FAILED")
        self.assertEqual(payload["executed_commands"], [])
        self.assertIn("discovery", payload)
        self.assertIn("No runnable command discovered", payload["execution"]["stderr"])


if __name__ == "__main__":
    unittest.main()
