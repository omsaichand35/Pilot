import json

from langchain_core.messages import AIMessage, SystemMessage

from Agents.CodingAgent.Agents.MLSupervisorAgent.ml_supervisor_prompt import ML_SUPERVISOR_SYSTEM_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


def _fallback_ml_plan() -> dict:
    return {
        "status": "ML_PLANNED",
        "problem_statement": "Build a complete machine learning project from the provided dataset and problem statement.",
        "dataset": {
            "path": "discover from user request or workspace",
            "format": "discover from file extension",
            "target_column": "discover from problem statement or dataset",
            "task_type": "discover from target and problem statement",
            "known_columns": [],
            "unknowns_to_discover": [
                "dataset path",
                "target column",
                "task type",
                "missing values",
                "feature types",
            ],
        },
        "project_planner": {
            "objective": "Create an end-to-end ML pipeline with data processing, training, evaluation, and reporting.",
            "success_metric": "choose the primary metric based on the ML task type",
            "secondary_metrics": ["baseline comparison", "error analysis"],
            "project_structure": [
                {"type": "directory", "path": "src"},
                {"type": "directory", "path": "reports"},
                {"type": "directory", "path": "artifacts"},
                {"type": "file", "path": "README.md", "purpose": "Explain the ML project, usage, metrics, and limitations."},
                {"type": "file", "path": "requirements.txt", "purpose": "List runtime dependencies."},
                {"type": "file", "path": "src/train.py", "purpose": "Run data loading, preprocessing, training, evaluation, and artifact export."},
            ],
            "execution_order": ["data", "research", "model", "training", "evaluation", "debug_improve", "final_report"],
        },
        "execution_dag": [
            {
                "id": "data",
                "agent": "DataAgent",
                "depends_on": [],
                "responsibility": "Load, validate, clean, split, and preprocess the dataset without leakage.",
                "tasks": [
                    "Discover dataset schema and target column.",
                    "Handle missing values and categorical/numeric features.",
                    "Create reproducible train/test split.",
                ],
                "outputs": ["validated dataset summary", "preprocessing pipeline"],
            },
            {
                "id": "research",
                "agent": "ResearchAgent",
                "depends_on": ["data"],
                "responsibility": "Select task type, baseline strategy, metrics, and model family.",
                "tasks": ["Classify the task as classification, regression, clustering, or forecasting.", "Choose primary and secondary metrics."],
                "outputs": ["modeling strategy"],
            },
            {
                "id": "model",
                "agent": "ModelAgent",
                "depends_on": ["data", "research"],
                "responsibility": "Define a baseline and practical candidate model pipeline.",
                "tasks": ["Build preprocessing plus model pipeline.", "Use simple strong baseline before optional tuning."],
                "outputs": ["trainable model pipeline"],
            },
            {
                "id": "training",
                "agent": "TrainingAgent",
                "depends_on": ["model"],
                "responsibility": "Train reproducibly and save artifacts.",
                "tasks": ["Set random seed.", "Train model.", "Save trained artifact."],
                "outputs": ["trained model artifact", "training logs"],
            },
            {
                "id": "evaluation",
                "agent": "EvaluationAgent",
                "depends_on": ["training"],
                "responsibility": "Evaluate on held-out data and produce a final report.",
                "tasks": ["Compute metrics.", "Generate error analysis.", "Write report with usage instructions."],
                "outputs": ["metrics file", "final report"],
            },
        ],
        "debug_improve_loop": {
            "trigger_conditions": ["training fails", "metrics are invalid", "data leakage is detected", "target column is missing"],
            "diagnostics": ["inspect schema", "check preprocessing", "check split", "check metric calculation"],
            "improvement_actions": ["repair data handling", "adjust model choice", "add validation", "simplify pipeline"],
            "stop_conditions": ["pipeline runs end to end", "metrics and report are produced", "Reviewer passes implementation"],
        },
        "implementation_guidance": {
            "recommended_stack": "Python with pandas and scikit-learn unless the problem requires another stack.",
            "files_to_create": ["README.md", "requirements.txt", "src/train.py"],
            "coding_requirements": [
                "The project must run from a single documented command.",
                "Do not require manual notebook steps.",
                "Save model and metrics artifacts.",
            ],
            "reproducibility": ["fixed random seed", "deterministic split", "documented dependencies"],
            "artifact_outputs": ["artifacts/model.joblib", "reports/metrics.json", "reports/final_report.md"],
            "run_command": "python src/train.py",
        },
        "review_requirements": {
            "must_verify": [
                "dataset loads correctly",
                "train/test split is separated",
                "model trains successfully",
                "evaluation metrics are produced",
                "final report explains usage and results",
            ],
            "failure_cases": ["missing dataset", "missing target column", "unsupported file format", "training error"],
            "minimum_acceptance": ["end-to-end run succeeds", "no leakage-prone preprocessing before split", "artifacts are saved"],
        },
        "final_report": {
            "sections": ["Problem", "Dataset", "Approach", "Metrics", "How to Run", "Limitations"],
            "include_metrics": True,
            "include_usage": True,
            "include_limitations": True,
        },
        "next_agent": "Coder",
    }


def ml_supervisor_agent(state: CodeState) -> dict:
    """Create an ML execution DAG before implementation."""
    prompt = SystemMessage(content=ML_SUPERVISOR_SYSTEM_PROMPT)
    response = safe_llm_invoke(llm, [prompt] + list(state["messages"]))

    try:
        payload = parse_json_from_llm(response.content)
        payload["next_agent"] = "Coder"
    except Exception:
        payload = _fallback_ml_plan()

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="MLSupervisor")],
        "next_step": "Coder",
    }
