import os
from typing import Annotated, Sequence, Literal
from typing_extensions import TypedDict

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_community.tools import DuckDuckGoSearchRun

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

# -------------------------------------------------------------------
# 1. Initialize LLM via OpenAI Client (pointing to NVIDIA API)
# -------------------------------------------------------------------
llm = ChatOpenAI(
    model="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1",
    temperature=0.6,
    max_completion_tokens=1024,
)

search_tool = DuckDuckGoSearchRun()
tools = [search_tool]

# Bind tools so LLM knows how to trigger function calls
llm_with_tools = llm.bind_tools(tools)

# -------------------------------------------------------------------
# 2. Define Graph State
# -------------------------------------------------------------------
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    next_step: str

# -------------------------------------------------------------------
# 3. Define Worker Agents
# -------------------------------------------------------------------
def researcher_agent(state: AgentState) -> dict:
    prompt = SystemMessage(
        content="You are a Researcher. You have access to a web search tool. "
                "Search the web to find up-to-date facts, statistics, and sources "
                "for the given query."
    )
    response = llm_with_tools.invoke([prompt] + list(state["messages"]))
    response.name = "Researcher"
    return {"messages": [response]}


def writer_agent(state: AgentState) -> dict:
    prompt = SystemMessage(
        content="You are a professional Writer. Take the facts, search results, "
                "and insights provided in the history and assemble them into "
                "a clear, well-structured summary."
    )
    response = llm.invoke([prompt] + list(state["messages"]))
    return {
        "messages": [HumanMessage(content=response.content, name="Writer")]
    }

# -------------------------------------------------------------------
# 4. Define Supervisor Node & Custom Routers
# -------------------------------------------------------------------
def supervisor_node(state: AgentState) -> dict:
    system_prompt = SystemMessage(
        content="You are a supervisor managing two agents: 'Researcher' and 'Writer'.\n"
                "1. If research or web searches are needed, pick 'Researcher'.\n"
                "2. If research exists and needs formatting/writing, pick 'Writer'.\n"
                "3. If the writer has already delivered a clean response, pick 'FINISH'.\n"
                "Respond with ONLY one word: 'Researcher', 'Writer', or 'FINISH'."
    )

    response = llm.invoke([system_prompt] + list(state["messages"]))
    decision = response.content.strip()

    if "Researcher" in decision:
        next_step = "Researcher"
    elif "Writer" in decision:
        next_step = "Writer"
    else:
        next_step = "FINISH"

    return {"next_step": next_step}


def supervisor_router(state: AgentState) -> Literal["Researcher", "Writer", "__end__"]:
    next_step = state.get("next_step", "FINISH")
    if next_step == "FINISH":
        return END
    return next_step


def researcher_router(state: AgentState) -> Literal["tools", "Supervisor"]:
    """Check if the researcher requested a tool call or is returning back to supervisor."""
    messages = state["messages"]
    last_message = messages[-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "Supervisor"

# -------------------------------------------------------------------
# 5. Assemble LangGraph Workflow
# -------------------------------------------------------------------
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("Researcher", researcher_agent)
workflow.add_node("Writer", writer_agent)

tool_node = ToolNode(tools)
workflow.add_node("tools", tool_node)

# Set Entry Point
workflow.set_entry_point("Supervisor")

# Supervisor Conditional Routing
workflow.add_conditional_edges(
    "Supervisor",
    supervisor_router,
    {
        "Researcher": "Researcher",
        "Writer": "Writer",
        END: END
    }
)

# Researcher Conditional Routing (Tools vs. Supervisor)
workflow.add_conditional_edges(
    "Researcher",
    researcher_router,
    {
        "tools": "tools",
        "Supervisor": "Supervisor"
    }
)

# Loop tool results back to Researcher
workflow.add_edge("tools", "Researcher")

# Loop Writer back to Supervisor
workflow.add_edge("Writer", "Supervisor")

# Compile Execution Graph
app = workflow.compile()

# -------------------------------------------------------------------
# 6. Execution Loop
# -------------------------------------------------------------------
if __name__ == "__main__":
    initial_input = {
        "messages": [
            HumanMessage(content="Explain quantum computing basics and why it matters.")
        ]
    }

    print("--- Starting Multi-Agent Task with Tools ---\n")
    for event in app.stream(initial_input, stream_mode="values"):
        # Safely handle state dictionary updates
        if "messages" in event and event["messages"]:
            latest_message = event["messages"][-1]
            sender = getattr(latest_message, "name", "System")

            print(f"[{sender}]:")
            if hasattr(latest_message, "tool_calls") and latest_message.tool_calls:
                print(f"  -> Executing Tool: {latest_message.tool_calls[0]['name']}")
            else:
                content_preview = str(latest_message.content)[:200].replace('\n', ' ')
                print(f"  -> {content_preview}...\n")
        elif "next_step" in event:
            print(f"[Supervisor Routing]: Next -> {event['next_step']}\n")