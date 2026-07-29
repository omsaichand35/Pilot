import json
import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from Agents.CodingAgent.Agents.BackendEngineerAgent.backend_engineer_agent import backend_engineer_agent
from Agents.CodingAgent.State.code_state import CodeState


class TestBackendEngineerAgent(unittest.TestCase):

    @patch("Agents.CodingAgent.Agents.BackendEngineerAgent.backend_engineer_agent.llm")
    def test_backend_engineer_returns_coder_handoff(self, mock_llm):
        mock_llm.invoke.return_value = AIMessage(content=json.dumps({
            "status": "BACKEND_DESIGNED",
            "backend_type": "REST API",
            "target_stack": "Python",
            "architecture_goals": ["Keep API simple"],
            "service_boundaries": [],
            "data_model": [],
            "api_contracts": [],
            "business_rules": [],
            "security": {
                "authentication": "",
                "authorization": [],
                "input_validation": [],
                "secrets": [],
                "abuse_prevention": []
            },
            "persistence_strategy": {
                "storage": "",
                "migrations": [],
                "transactions": [],
                "backup_or_recovery": ""
            },
            "integration_points": [],
            "operational_notes": {
                "logging": [],
                "monitoring": [],
                "performance": [],
                "reliability": []
            },
            "implementation_guidance": {
                "module_structure": [],
                "error_handling": [],
                "testing_strategy": [],
                "platform_notes": []
            },
            "implementation_constraints": [],
            "acceptance_criteria": [],
            "next_agent": "Coder"
        }))
        state: CodeState = {
            "messages": [HumanMessage(content="Plan backend for a todo API")],
            "next_step": ""
        }

        result = backend_engineer_agent(state)

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(result["messages"][0].name, "BackendEngineer")


if __name__ == "__main__":
    unittest.main()
