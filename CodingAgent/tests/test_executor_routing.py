import unittest
from langchain_core.messages import AIMessage

from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.route.execute_router import execute_router


class TestExecutorRouting(unittest.TestCase):

    def test_execute_router_tool_calls(self):
        msg = AIMessage(
            content="",
            tool_calls=[{"name": "run_command", "args": {"command": "python test.py"}, "id": "1"}]
        )
        state: CodeState = {"messages": [msg], "next_step": ""}
        self.assertEqual(execute_router(state), "TERMINAL_TOOLS")

    def test_execute_router_successful_execution(self):
        msg_content = """{
            "status": "SUCCESS",
            "execution": {
                "success": true,
                "return_code": 0,
                "stdout": "All tests passed",
                "stderr": ""
            },
            "next_agent": "FINISH"
        }"""
        msg = AIMessage(content=msg_content)
        state: CodeState = {"messages": [msg], "next_step": ""}
        self.assertEqual(execute_router(state), "FINISH")

    def test_execute_router_failed_execution(self):
        msg_content = """{
            "status": "FAILED",
            "execution": {
                "success": false,
                "return_code": 1,
                "stdout": "",
                "stderr": "SyntaxError: invalid syntax"
            },
            "next_agent": "Reviewer"
        }"""
        msg = AIMessage(content=msg_content)
        state: CodeState = {"messages": [msg], "next_step": ""}
        self.assertEqual(execute_router(state), "Reviewer")


if __name__ == "__main__":
    unittest.main()
