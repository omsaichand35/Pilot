import json
import shutil
import unittest

from langchain_core.messages import AIMessage

from Agents.CodingAgent.Agents.CodeAgent.coding_agent import coding_agent
from Agents.CodingAgent.tools.workspace import Workspace


class TestCodingAgentRepairs(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.project_name = "_TestCoderRepairProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        Workspace.create_project(self.project_name)

    def tearDown(self):
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def test_coder_repairs_simple_undefined_assignment_from_analysis(self):
        target = self.project_dir / "src" / "calculator.py"
        target.parent.mkdir()
        target.write_text(
            "class Calculator:\n"
            "    def __init__(self, root):\n"
            "        self.root = pilli_pilla\n",
            encoding="utf-8",
        )
        analysis = {
            "status": "FAILED",
            "static_checks": [{
                "file": "src/calculator.py",
                "stderr": "Possible undefined name `pilli_pilla` at src/calculator.py:3.",
            }],
            "tasks": [{
                "id": 1,
                "target": ["src/calculator.py"],
                "description": "Replace pilli_pilla with root.",
            }],
            "next_agent": "Coder",
        }
        state = {
            "messages": [AIMessage(content=json.dumps(analysis), name="Analyzer")],
            "next_step": "Coder",
        }

        result = coding_agent(state)
        payload = json.loads(result["messages"][0].content)

        self.assertEqual(result["next_step"], "Reviewer")
        self.assertEqual(payload["modified_files"][0]["path"], "src/calculator.py")
        self.assertIn("self.root = root", payload["modified_files"][0]["content"])


if __name__ == "__main__":
    unittest.main()
