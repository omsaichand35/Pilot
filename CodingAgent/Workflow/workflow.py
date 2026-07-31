from langgraph.graph import StateGraph, END, START
from langgraph.prebuilt import ToolNode

from Agents.CodingAgent.Agents.AnalysisAgent.analysis_agent import analysis_agent
from Agents.CodingAgent.Agents.BackendEngineerAgent.backend_engineer_agent import backend_engineer_agent
from Agents.CodingAgent.Agents.CodeAgent.coding_agent import coding_agent
from Agents.CodingAgent.Agents.CodeAgent.materialize_files import materialize_coder_files
from Agents.CodingAgent.Agents.DesignAgent.design_agent import design_agent
from Agents.CodingAgent.Agents.ExecuteAgent.executor_agent import executor_agent
from Agents.CodingAgent.Agents.FileReviewerAgent.file_reviewer_agent import file_reviewer_agent
from Agents.CodingAgent.Agents.MLSupervisorAgent.ml_supervisor_agent import ml_supervisor_agent
from Agents.CodingAgent.Agents.PlanAgent.plan_agent import planner_agent
from Agents.CodingAgent.Agents.ResearchAgent.research_agent import research_agent
from Agents.CodingAgent.Agents.ReviewAgent.review_agent import review_agent
from Agents.CodingAgent.Agents.Supervisor.supervisor_agent import supervisor_node
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.route.analyze_router import analyze_router
from Agents.CodingAgent.route.backend_engineer_router import backend_engineer_router
from Agents.CodingAgent.route.code_router import coder_router
from Agents.CodingAgent.route.design_router import design_router
from Agents.CodingAgent.route.execute_router import execute_router
from Agents.CodingAgent.route.file_review_router import file_review_router
from Agents.CodingAgent.route.materialize_router import materialize_router
from Agents.CodingAgent.route.ml_supervisor_router import ml_supervisor_router
from Agents.CodingAgent.route.research_router import research_router
from Agents.CodingAgent.route.router import supervisor_router
from Agents.CodingAgent.route.tool_return_router import tool_return_router
from Agents.CodingAgent.tools.registry import ALL_TOOLS, WEB_TOOLS

workflow = StateGraph(CodeState)

# Add nodes
workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("Planner", planner_agent)
workflow.add_node("Designer", design_agent)
workflow.add_node("BackendEngineer", backend_engineer_agent)
workflow.add_node("MLSupervisor", ml_supervisor_agent)
workflow.add_node("Coder", coding_agent)
workflow.add_node("FILE_MATERIALIZER", materialize_coder_files)
workflow.add_node("FileReviewer", file_reviewer_agent)  # Per-file lightweight review
workflow.add_node("Reviewer", review_agent)
workflow.add_node("Executor", executor_agent)
workflow.add_node("Analyzer", analysis_agent)
workflow.add_node("Researcher", research_agent)

# Add tools
file_tools = ToolNode(ALL_TOOLS)
workflow.add_node("FILESYSTEM_TOOLS", file_tools)

terminal_tools = ToolNode(ALL_TOOLS)
workflow.add_node("TERMINAL_TOOLS", terminal_tools)

web_tools = ToolNode(WEB_TOOLS)
workflow.add_node("WEB_TOOLS", web_tools)

# Add edges
workflow.add_edge(START, "Supervisor")

workflow.add_conditional_edges(
    "Supervisor",
    supervisor_router,
    {
        "Planner": "Planner",
        "Analyzer": "Analyzer",
        "Researcher": "Researcher",
        "Designer": "Designer",
        "BackendEngineer": "BackendEngineer",
        "MLSupervisor": "MLSupervisor",
        "Executor": "Executor",
        "FINISH": END,
        END: END
    }
)

workflow.add_conditional_edges(
    "Researcher",
    research_router,
    {
        "FILESYSTEM_TOOLS": "FILESYSTEM_TOOLS",
        "WEB_TOOLS": "WEB_TOOLS",
        "Planner": "Planner",
        "Analyzer": "Analyzer",
        "Designer": "Designer",
        "BackendEngineer": "BackendEngineer",
        "MLSupervisor": "MLSupervisor",
        "Coder": "Coder",
        "FINISH": END,
        END: END,
    }
)

workflow.add_conditional_edges(
    "Analyzer",
    analyze_router,
    {
        "FILESYSTEM_TOOLS": "FILESYSTEM_TOOLS",
        "TERMINAL_TOOLS": "TERMINAL_TOOLS",
        "Coder": "Coder",
        "FINISH": END,
        END: END,
    }
)

workflow.add_conditional_edges(
    "Planner",
    supervisor_router,
    {
        "Designer": "Designer",
        "BackendEngineer": "BackendEngineer",
        "MLSupervisor": "MLSupervisor",
        "Coder": "Coder",
        "FINISH": END,
        END: END,
    }
)
workflow.add_conditional_edges(
    "MLSupervisor",
    ml_supervisor_router,
    {
        "Coder": "Coder",
    }
)
workflow.add_conditional_edges(
    "Designer",
    design_router,
    {
        "BackendEngineer": "BackendEngineer",
        "Coder": "Coder",
    }
)
workflow.add_conditional_edges(
    "BackendEngineer",
    backend_engineer_router,
    {
        "Coder": "Coder",
    }
)
workflow.add_conditional_edges(
    "Coder",
    coder_router,
    {
        "FILESYSTEM_TOOLS": "FILESYSTEM_TOOLS",
        "FILE_MATERIALIZER": "FILE_MATERIALIZER",
        "FileReviewer": "FileReviewer",
        "Reviewer": "Reviewer",
        "Coder": "Coder",  # Self-loop for progress-only responses (retry)
    }
)

workflow.add_conditional_edges(
    "FILESYSTEM_TOOLS",
    tool_return_router,
    {
        "Analyzer": "Analyzer",
        "Researcher": "Researcher",
        "Coder": "Coder",
        "Executor": "Executor",
    }
)
workflow.add_conditional_edges(
    "FILE_MATERIALIZER",
    materialize_router,
    {
        "Coder": "Coder",
        "FileReviewer": "FileReviewer",
        "Reviewer": "Reviewer",
    }
)

workflow.add_conditional_edges(
    "FileReviewer",
    file_review_router,
    {
        "Coder": "Coder",
        "Reviewer": "Reviewer",
        "FILE_MATERIALIZER": "FILE_MATERIALIZER",
        "FILESYSTEM_TOOLS": "FILESYSTEM_TOOLS",
        "FileReviewer": "FileReviewer",
    }
)

workflow.add_conditional_edges(
    "Reviewer",
    supervisor_router,
    {
        "Coder": "Coder",
        "Executor": "Executor",
        "Researcher": "Researcher",
        "Designer": "Designer",
        "BackendEngineer": "BackendEngineer",
        "MLSupervisor": "MLSupervisor",
        "FINISH": END,
        END: END
    }
)

workflow.add_conditional_edges(
    "Executor",
    execute_router,
    {
        "TERMINAL_TOOLS": "TERMINAL_TOOLS",
        "Reviewer": "Reviewer",
        "FINISH": END,
        END: END
    }
)

workflow.add_conditional_edges(
    "TERMINAL_TOOLS",
    tool_return_router,
    {
        "Analyzer": "Analyzer",
        "Researcher": "Researcher",
        "Coder": "Coder",
        "Executor": "Executor",
    }
)

workflow.add_conditional_edges(
    "WEB_TOOLS",
    tool_return_router,
    {
        "Researcher": "Researcher",
    }
)

app = workflow.compile()
