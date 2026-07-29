import unittest
from unittest.mock import patch
from langchain_core.messages import AIMessage, HumanMessage

from Agents.CodingAgent.Agents.ReviewAgent.review_agent import review_agent
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.route.router import supervisor_router
from langgraph.graph import END


class TestStopOnSuccess(unittest.TestCase):

    @patch("Agents.CodingAgent.Agents.ReviewAgent.review_agent.llm")
    def test_review_agent_pass_sets_finish(self, mock_llm):
        pass_response = """{
            "status": "PASS",
            "summary": "Implementation is complete and verified.",
            "next_agent": "Coder"
        }"""
        mock_llm.invoke.return_value = AIMessage(content=pass_response)
        state: CodeState = {"messages": [HumanMessage(content="Build app")], "next_step": ""}

        result = review_agent(state)
        self.assertEqual(result["next_step"], "FINISH")

        # Verify supervisor_router returns END when next_step is FINISH
        state["next_step"] = result["next_step"]
        route = supervisor_router(state)
        self.assertIn(route, ["FINISH", END])

    @patch("Agents.CodingAgent.Agents.ReviewAgent.review_agent.llm")
    def test_review_agent_pass_with_command_sets_executor(self, mock_llm):
        pass_response = """{
            "status": "PASS",
            "summary": "Implementation is complete and verified.",
            "command": "python app.py",
            "next_agent": "FINISH"
        }"""
        mock_llm.invoke.return_value = AIMessage(content=pass_response)
        state: CodeState = {"messages": [HumanMessage(content="Build app")], "next_step": ""}

        result = review_agent(state)
        self.assertEqual(result["next_step"], "Executor")

    @patch("Agents.CodingAgent.Agents.ReviewAgent.review_agent.llm")
    def test_review_agent_fail_sets_coder(self, mock_llm):
        fail_response = """{
            "status": "FAIL",
            "summary": "Syntax error found.",
            "next_agent": "Coder"
        }"""
        mock_llm.invoke.return_value = AIMessage(content=fail_response)
        state: CodeState = {"messages": [HumanMessage(content="Build app")], "next_step": ""}

        result = review_agent(state)
        self.assertEqual(result["next_step"], "Coder")

        state["next_step"] = result["next_step"]
        route = supervisor_router(state)
        self.assertEqual(route, "Coder")

    def test_review_agent_fast_passes_materialized_analyzer_fix(self):
        analysis = """{
            "status": "FAILED",
            "affected_files": ["src/calculator.py"],
            "next_agent": "Coder"
        }"""
        coder = """{
            "status": "success",
            "modified_files": [
                {
                    "path": "src/calculator.py",
                    "language": "python",
                    "content": "class Calculator:\\n    def __init__(self, root):\\n        self.root = root\\n"
                }
            ],
            "next_agent": "Reviewer"
        }"""

        from Agents.CodingAgent.tools.workspace import Workspace
        import shutil

        Workspace.initialize()
        project_name = "_TestFastReviewProject"
        project_dir = Workspace.PROJECTS_DIR / project_name
        if project_dir.exists():
            shutil.rmtree(project_dir)
        Workspace.create_project(project_name)
        try:
            target = project_dir / "src" / "calculator.py"
            target.parent.mkdir()
            target.write_text(
                "class Calculator:\n    def __init__(self, root):\n        self.root = root\n",
                encoding="utf-8",
            )
            state: CodeState = {
                "messages": [
                    AIMessage(content=analysis, name="Analyzer"),
                    AIMessage(content=coder, name="Coder"),
                ],
                "next_step": "Reviewer",
            }

            result = review_agent(state)

            self.assertEqual(result["next_step"], "FINISH")
            self.assertIn('"status": "PASS"', result["messages"][0].content)
        finally:
            if project_dir.exists():
                shutil.rmtree(project_dir)


if __name__ == "__main__":
    unittest.main()
