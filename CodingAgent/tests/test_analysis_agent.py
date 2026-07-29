import json
import shutil
import unittest

from langchain_core.messages import HumanMessage, ToolMessage

from Agents.CodingAgent.Agents.AnalysisAgent.analysis_agent import analysis_agent, _terminal_commands
from Agents.CodingAgent.tools.registry import ALL_TOOLS
from Agents.CodingAgent.tools.workspace import Workspace


TOOLS_BY_NAME = {tool.name: tool for tool in ALL_TOOLS}


class TestAnalysisAgent(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.project_name = "_TestAnalysisProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        Workspace.create_project(self.project_name)

    def tearDown(self):
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def run_analysis_to_final(self, prompt: str):
        state = {
            "messages": [HumanMessage(content=prompt)],
            "next_step": "Analyzer",
        }

        for _ in range(5):
            result = analysis_agent(state)
            message = result["messages"][0]
            state["messages"].append(message)
            state["next_step"] = result["next_step"]

            if not getattr(message, "tool_calls", None):
                return result, json.loads(message.content)

            for tool_call in message.tool_calls:
                tool = TOOLS_BY_NAME[tool_call["name"]]
                output = tool.invoke(tool_call["args"])
                content = output if isinstance(output, str) else json.dumps(output)
                state["messages"].append(ToolMessage(
                    content=content,
                    name=tool_call["name"],
                    tool_call_id=tool_call["id"],
                ))

        raise AssertionError("Analyzer did not produce a final report")

    def test_analysis_finds_python_syntax_errors(self):
        target = self.project_dir / "bad.py"
        target.write_text("def broken(:\n    pass\n", encoding="utf-8")

        result, payload = self.run_analysis_to_final("Analyze this code folder")

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(payload["status"], "FAILED")
        self.assertEqual(payload["affected_files"], ["bad.py"])
        self.assertEqual(payload["tasks"][0]["target"], ["bad.py"])

    def test_analysis_finds_runtime_errors(self):
        target = self.project_dir / "main.py"
        target.write_text("raise RuntimeError('boom')\n", encoding="utf-8")

        result, payload = self.run_analysis_to_final("Analyze project runtime")

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(payload["status"], "FAILED")
        self.assertTrue(any("main.py" in check["command"] for check in payload["runtime_checks"]))
        self.assertTrue(any("RuntimeError" in check["stderr"] for check in payload["runtime_checks"]))

    def test_analysis_runs_python_files_under_src(self):
        src_dir = self.project_dir / "src"
        src_dir.mkdir()
        target = src_dir / "calculator.py"
        target.write_text("missing_name\n", encoding="utf-8")

        result, payload = self.run_analysis_to_final("Analyze project runtime")

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(payload["status"], "FAILED")
        self.assertIn("src/calculator.py", payload["affected_files"])
        self.assertTrue(any("missing_name" in check["stderr"] for check in payload["static_checks"]))

    def test_analysis_finds_undefined_name_before_gui_runtime_can_hide_it(self):
        src_dir = self.project_dir / "src"
        src_dir.mkdir()
        target = src_dir / "calculator.py"
        target.write_text(
            "class Calculator:\n"
            "    def __init__(self, root):\n"
            "        self.root = pilli_pilla\n",
            encoding="utf-8",
        )

        result, payload = self.run_analysis_to_final("Analyze project runtime")

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(payload["status"], "FAILED")
        self.assertIn("src/calculator.py", payload["affected_files"])
        self.assertTrue(any("pilli_pilla" in check["stderr"] for check in payload["static_checks"]))

    def test_analysis_finishes_when_no_errors_found(self):
        target = self.project_dir / "main.py"
        target.write_text("print('ok')\n", encoding="utf-8")

        result, payload = self.run_analysis_to_final("Analyze project folder")

        self.assertEqual(result["next_step"], "FINISH")
        self.assertEqual(payload["status"], "ANALYZED")
        self.assertEqual(payload["affected_files"], [])

    def test_analysis_skips_interactive_gui_runtime_commands(self):
        target = self.project_dir / "src" / "calculator.py"
        target.parent.mkdir()
        target.write_text(
            "import tkinter as tk\n"
            "def main():\n"
            "    root = tk.Tk()\n"
            "    root.mainloop()\n",
            encoding="utf-8",
        )

        commands = _terminal_commands(self.project_dir, [target])

        self.assertTrue(any("compileall" in command for command in commands))
        self.assertFalse(any("src/calculator.py" in command for command in commands))

    def test_analysis_uses_project_name_from_request(self):
        other_project = Workspace.PROJECTS_DIR / "_NamedAnalysisProject"
        if other_project.exists():
            shutil.rmtree(other_project)
        other_project.mkdir(parents=True)
        try:
            (other_project / "main.py").write_text("raise ValueError('named')\n", encoding="utf-8")
            result, payload = self.run_analysis_to_final("Analyze _NamedAnalysisProject folder")

            self.assertEqual(result["next_step"], "Coder")
            self.assertEqual(payload["project_root"], str(other_project))
            self.assertEqual(payload["affected_files"], ["main.py"])
        finally:
            if other_project.exists():
                shutil.rmtree(other_project)

    def test_analysis_fuzzy_matches_misspelled_project_name(self):
        portfolio_project = Workspace.PROJECTS_DIR / "Portfolio"
        portfolio_project.mkdir(parents=True, exist_ok=True)
        marker = portfolio_project / "index.html"
        original = marker.read_text(encoding="utf-8") if marker.exists() else None
        marker.write_text("<!doctype html>\n<title>Portfolio</title>\n", encoding="utf-8")
        try:
            result, payload = self.run_analysis_to_final("Analyze the portifolio project from the workspace.")

            self.assertEqual(result["next_step"], "FINISH")
            self.assertEqual(payload["project_root"], str(portfolio_project))
            self.assertIn("index.html", payload["files_analyzed"])
        finally:
            if original is None:
                marker.unlink(missing_ok=True)
            else:
                marker.write_text(original, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
