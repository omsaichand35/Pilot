import json
import shutil
import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from Agents.CodingAgent.Agents.CodeAgent.coding_agent import coding_agent
from Agents.CodingAgent.Agents.ReviewAgent.review_agent import review_agent
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.plan_execution import (
    completed_workflow_ids,
    has_pending_workflow,
    latest_plan,
    next_workflow_item,
)
from Agents.CodingAgent.utils.project_context import snapshot_project


class TestPhasedGeneration(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.project_name = "_TestPhasedGenerationProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        Workspace.create_project(self.project_name)

    def tearDown(self):
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def _plan_message(self):
        plan = {
            "objective": "Build NebulaOS incrementally.",
            "project": {
                "name": self.project_name,
                "type": "web app",
                "language": "HTML/CSS/JavaScript",
                "framework": "none",
            },
            "files": [
                {"path": "index.html", "purpose": "App shell"},
                {"path": "js/windowManager.js", "purpose": "Window behavior"},
                {"path": "css/desktop.css", "purpose": "Desktop styles"},
            ],
            "workflow": [
                {
                    "id": 1,
                    "agent": "Coder",
                    "title": "Create app shell",
                    "target": ["index.html"],
                    "description": "Create the minimum runnable shell.",
                    "depends_on": [],
                },
                {
                    "id": 2,
                    "agent": "Coder",
                    "title": "Add window manager",
                    "target": ["js/windowManager.js", "css/desktop.css"],
                    "description": "Add draggable windows and desktop styles.",
                    "depends_on": [1],
                },
            ],
            "dependencies": [],
            "next_agent": "Coder",
        }
        return AIMessage(content=json.dumps(plan), name="Planner")

    def test_next_workflow_item_respects_completed_tasks_and_dependencies(self):
        state = {
            "messages": [
                self._plan_message(),
                AIMessage(
                    content=json.dumps({"completed_tasks": [1]}),
                    name="Coder",
                ),
            ],
            "next_step": "Coder",
        }

        plan = latest_plan(state)
        next_item = next_workflow_item(plan, completed_workflow_ids(state))

        self.assertEqual(next_item["id"], 2)
        self.assertTrue(has_pending_workflow(state))

    def test_project_snapshot_includes_tree_and_existing_code(self):
        target = self.project_dir / "index.html"
        target.write_text("<main>NebulaOS</main>", encoding="utf-8")

        snapshot = snapshot_project(target_paths=["index.html"])

        self.assertIn("index.html", snapshot["tree"])
        self.assertEqual(snapshot["files"][0]["path"], "index.html")
        self.assertIn("NebulaOS", snapshot["files"][0]["content"])

    @patch("Agents.CodingAgent.Agents.CodeAgent.coding_agent.safe_llm_invoke")
    def test_coder_receives_scoped_phase_contract_and_project_context(self, mock_invoke):
        mock_invoke.return_value = AIMessage(content=json.dumps({
            "status": "success",
            "summary": "Created shell.",
            "completed_tasks": [1],
            "generated_files": [{
                "path": "index.html",
                "language": "html",
                "content": "<!doctype html><title>NebulaOS</title>",
            }],
            "modified_files": [],
            "warnings": [],
            "errors": [],
            "next_agent": "Reviewer",
        }))
        state = {
            "messages": [
                HumanMessage(content="Build NebulaOS"),
                self._plan_message(),
            ],
            "next_step": "Coder",
        }

        result = coding_agent(state)

        sent_messages = mock_invoke.call_args.args[1]
        combined = "\n".join(str(getattr(message, "content", "")) for message in sent_messages)
        self.assertIn('"task_type": "phased_generation"', combined)
        self.assertIn('"id": 1', combined)
        self.assertIn("Existing project context", combined)
        self.assertEqual(result["next_step"], "Reviewer")

    @patch("Agents.CodingAgent.Agents.ReviewAgent.review_agent.llm")
    def test_reviewer_routes_back_to_coder_when_plan_has_pending_work(self, mock_llm):
        mock_llm.invoke.return_value = AIMessage(content=json.dumps({
            "status": "PASS",
            "summary": "Phase passed.",
            "verification": {
                "requirements_verified": True,
                "architecture_verified": True,
                "runtime_verified": True,
                "logic_verified": True,
            },
            "review": {"overall": 8},
            "issues": [],
            "verified_checks": [],
            "recommendations": [],
            "command": "",
            "next_agent": "FINISH",
        }))
        state = {
            "messages": [
                HumanMessage(content="Build NebulaOS"),
                self._plan_message(),
                AIMessage(
                    content=json.dumps({
                        "status": "success",
                        "completed_tasks": [1],
                        "generated_files": [],
                        "modified_files": [],
                    }),
                    name="Coder",
                ),
            ],
            "next_step": "Reviewer",
        }

        result = review_agent(state)

        self.assertEqual(result["next_step"], "Coder")


if __name__ == "__main__":
    unittest.main()
