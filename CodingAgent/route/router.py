from langgraph.graph import END
from typing_extensions import Literal

from Agents.CodingAgent.State.code_state import CodeState


def supervisor_router(state: CodeState) -> Literal["Planner", "Researcher", "Designer", "BackendEngineer", "MLSupervisor", "Analyzer", "Coder", "Executor", "Reviewer", "FINISH"]:
   next_step = state.get("next_step", "")
   if next_step in {"FINISH", END, "__end__"}:
       return "FINISH"
   return next_step
