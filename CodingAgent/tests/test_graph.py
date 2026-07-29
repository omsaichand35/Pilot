import unittest
from langchain_core.messages import AIMessage, ToolMessage, HumanMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.Workflow.workflow import app
from Agents.CodingAgent.route.code_router import coder_router
from Agents.CodingAgent.route.design_router import design_router
from Agents.CodingAgent.route.research_router import research_router
from Agents.CodingAgent.route.tool_return_router import tool_return_router
from Agents.CodingAgent.tools.registry import WEB_TOOLS


class TestGraphRouting(unittest.TestCase):

    def test_coder_router_with_tool_calls(self):
        msg_with_tools = AIMessage(
            content="",
            tool_calls=[{"name": "create_file", "args": {"path": "test.py", "content": "# hi"}, "id": "call_1"}]
        )
        state: CodeState = {
            "messages": [msg_with_tools],
            "next_step": ""
        }
        route = coder_router(state)
        self.assertEqual(route, "FILESYSTEM_TOOLS")

    def test_coder_router_without_tool_calls(self):
        msg_without_tools = AIMessage(content="Code written successfully.")
        state: CodeState = {
            "messages": [msg_without_tools],
            "next_step": ""
        }
        route = coder_router(state)
        self.assertEqual(route, "FILE_MATERIALIZER")

    def test_graph_edges(self):
        # Verify compiled app structure contains edge from FILESYSTEM_TOOLS to Coder
        graph_nodes = app.nodes
        self.assertIn("Coder", graph_nodes)
        self.assertIn("FILESYSTEM_TOOLS", graph_nodes)
        self.assertIn("FILE_MATERIALIZER", graph_nodes)
        self.assertIn("Reviewer", graph_nodes)
        self.assertIn("Planner", graph_nodes)
        self.assertIn("Designer", graph_nodes)
        self.assertIn("BackendEngineer", graph_nodes)
        self.assertIn("MLSupervisor", graph_nodes)
        self.assertIn("Researcher", graph_nodes)
        self.assertIn("WEB_TOOLS", graph_nodes)
        self.assertIn("Supervisor", graph_nodes)
        self.assertIn("Researcher", app.get_graph().nodes)

    def test_design_router_routes_full_stack_work_to_backend_engineer(self):
        state: CodeState = {
            "messages": [
                HumanMessage(content="Build a dashboard UI with login, API endpoints, and database storage")
            ],
            "next_step": "Designer"
        }
        route = design_router(state)
        self.assertEqual(route, "BackendEngineer")

    def test_design_router_routes_ui_only_work_to_coder(self):
        state: CodeState = {
            "messages": [
                HumanMessage(content="Design a responsive portfolio page layout")
            ],
            "next_step": "Designer"
        }
        route = design_router(state)
        self.assertEqual(route, "Coder")

    def test_design_router_keeps_browser_local_persistence_on_coder_path(self):
        state: CodeState = {
            "messages": [
                HumanMessage(content=(
                    "Design a browser desktop app with IndexedDB, LocalStorage, "
                    "offline PWA support, and multiple application windows."
                ))
            ],
            "next_step": "Designer",
        }
        route = design_router(state)
        self.assertEqual(route, "Coder")

    def test_tool_return_router_returns_to_researcher(self):
        msg_with_tools = AIMessage(
            content="__RESEARCHER_FILESYSTEM_SCAN__",
            name="Researcher",
            tool_calls=[{"name": "list_directory", "args": {"path": "."}, "id": "call_1"}]
        )
        state: CodeState = {
            "messages": [msg_with_tools, ToolMessage(content="[]", tool_call_id="call_1")],
            "next_step": "Researcher"
        }
        route = tool_return_router(state)
        self.assertEqual(route, "Researcher")

    def test_research_router_routes_web_search_to_web_tools(self):
        msg_with_tools = AIMessage(
            content="__RESEARCHER_WEB_SEARCH__",
            name="Researcher",
            tool_calls=[{"name": "web_search", "args": {"query": "LangGraph ToolNode"}, "id": "call_1"}]
        )
        state: CodeState = {
            "messages": [msg_with_tools],
            "next_step": "Researcher"
        }
        route = research_router(state)
        self.assertEqual(route, "WEB_TOOLS")

    def test_web_search_registered_separately(self):
        self.assertTrue(any(tool.name == "web_search" for tool in WEB_TOOLS))


if __name__ == "__main__":
    unittest.main()
