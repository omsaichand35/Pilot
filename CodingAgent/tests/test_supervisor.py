import unittest
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage

from Agents.CodingAgent.Agents.Supervisor.supervisor_agent import supervisor_node
from Agents.CodingAgent.State.code_state import CodeState


class TestSupervisorNode(unittest.TestCase):

    @patch("Agents.CodingAgent.Agents.Supervisor.supervisor_agent.llm")
    def test_supervisor_node_returns_planner(self, mock_llm):
        mock_llm.invoke.return_value = AIMessage(content="Planner")
        state: CodeState = {"messages": [HumanMessage(content="Build a calculator")], "next_step": ""}
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Planner")

    def test_supervisor_routes_large_build_request_to_planner_without_research(self):
        state: CodeState = {
            "messages": [
                HumanMessage(content=(
                    "You are a senior frontend engineer. Build a production-quality "
                    "browser application called NebulaOS using HTML, CSS, and vanilla JavaScript."
                ))
            ],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Planner")

    @patch("Agents.CodingAgent.Agents.Supervisor.supervisor_agent.llm")
    def test_supervisor_node_sanitizes_conversational_response(self, mock_llm):
        # Model returns long conversational text containing python code instead of a single word
        mock_llm.invoke.return_value = AIMessage(
            content="Here is a simple calculator:\n```python\nclass Calc:\n pass\n```"
        )
        state: CodeState = {"messages": [HumanMessage(content="Make a simple calculator")], "next_step": ""}
        result = supervisor_node(state)
        # Should sanitize and fallback to 'Planner' without causing KeyError
        self.assertIn(result["next_step"], ["Planner", "FINISH"])

    def test_supervisor_routes_analyze_folder_to_analyzer(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Analyze this code folder for runtime errors")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Analyzer")

    def test_supervisor_routes_context_request_to_researcher(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Research this project and summarize existing patterns")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Researcher")

    def test_supervisor_routes_design_request_to_designer(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Design a responsive mobile web app interface")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Designer")

    def test_supervisor_routes_backend_design_request_to_backend_engineer(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Design the backend API routes and database schema")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "BackendEngineer")

    def test_supervisor_routes_dataset_problem_to_ml_supervisor(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Given this CSV dataset and problem statement, build a classification model and final report")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "MLSupervisor")

    def test_supervisor_does_not_route_backend_data_model_to_ml_supervisor(self):
        state: CodeState = {
            "messages": [HumanMessage(content="Design the backend data model, API routes, and JSON schema")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "BackendEngineer")

    @patch("Agents.CodingAgent.Agents.Supervisor.supervisor_agent.llm")
    def test_supervisor_does_not_route_generic_report_to_ml_supervisor(self, mock_llm):
        mock_llm.invoke.return_value = AIMessage(content="Planner")
        state: CodeState = {
            "messages": [HumanMessage(content="Build a project that generates a final report from JSON files")],
            "next_step": "",
        }
        result = supervisor_node(state)
        self.assertEqual(result["next_step"], "Planner")


if __name__ == "__main__":
    unittest.main()
