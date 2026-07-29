import json
import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from Agents.CodingAgent.Agents.MLSupervisorAgent.ml_supervisor_agent import ml_supervisor_agent
from Agents.CodingAgent.State.code_state import CodeState


class TestMLSupervisorAgent(unittest.TestCase):

    @patch("Agents.CodingAgent.Agents.MLSupervisorAgent.ml_supervisor_agent.llm")
    def test_ml_supervisor_returns_coder_handoff(self, mock_llm):
        mock_llm.invoke.return_value = AIMessage(content=json.dumps({
            "status": "ML_PLANNED",
            "problem_statement": "Predict churn",
            "dataset": {
                "path": "data/churn.csv",
                "format": "csv",
                "target_column": "churn",
                "task_type": "classification",
                "known_columns": [],
                "unknowns_to_discover": []
            },
            "project_planner": {
                "objective": "Train and evaluate a churn classifier",
                "success_metric": "f1",
                "secondary_metrics": [],
                "project_structure": [],
                "execution_order": []
            },
            "execution_dag": [],
            "debug_improve_loop": {
                "trigger_conditions": [],
                "diagnostics": [],
                "improvement_actions": [],
                "stop_conditions": []
            },
            "implementation_guidance": {
                "recommended_stack": "Python",
                "files_to_create": [],
                "coding_requirements": [],
                "reproducibility": [],
                "artifact_outputs": [],
                "run_command": "python src/train.py"
            },
            "review_requirements": {
                "must_verify": [],
                "failure_cases": [],
                "minimum_acceptance": []
            },
            "final_report": {
                "sections": [],
                "include_metrics": True,
                "include_usage": True,
                "include_limitations": True
            },
            "next_agent": "Coder"
        }))
        state: CodeState = {
            "messages": [HumanMessage(content="Use data/churn.csv to build a churn model")],
            "next_step": ""
        }

        result = ml_supervisor_agent(state)

        self.assertEqual(result["next_step"], "Coder")
        self.assertEqual(result["messages"][0].name, "MLSupervisor")


if __name__ == "__main__":
    unittest.main()
