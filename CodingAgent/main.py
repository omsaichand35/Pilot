import winsound

from langchain_core.messages import HumanMessage

from Agents.CodingAgent.Workflow.workflow import app
from Agents.CodingAgent.config.config import llm
from Agents.CodingAgent.tools.workspace import Workspace
from Agents.CodingAgent.utils.input_reader import read_user_query


def initialize_workspace():
    """
    Initialize the workspace and create/open the default project.
    """

    Workspace.initialize()

    project_name = "DefaultProject"

    try:
        Workspace.open_project(project_name)
    except FileNotFoundError:
        Workspace.create_project(project_name)

    print(f"\nWorkspace initialized.")
    print(f"Project : {Workspace.current_project}")
    print(f"Location: {Workspace.get_project_root()}\n")


def main():

    initialize_workspace()

    print("Tip: type /multi to paste a multiline task, then finish with /end.")

    while True:

        query = read_user_query()

        if query.strip().lower() in {"exit", "quit"}:
            break

        if not query.strip():
            continue

        state = {
            "messages": [
                HumanMessage(content=query)
            ],
            "next_step": ""
        }

        print(f"\n{'*' * 30} MultiAgentic Workflow started. {'*' * 30}\n")

        print(
            f"Project Info:\n"
            f"\tModel Name : {llm.model_name}\n"
            f"\tProject    : {Workspace.current_project}\n"
            f"\tTask       : {query}"
        )

        for event in app.stream(state):

            for node_name, node_output in event.items():

                print(f"\n{'=' * 60}")
                print(f"Route -> {node_name}")
                print(f"{'=' * 60}\n")

                if "messages" in node_output:

                    latest_message = node_output["messages"][-1]

                    print(latest_message.content)

                if "next_step" in node_output:

                    print(f"Next Step: {node_output['next_step']}")

        print(f"\n{'*' * 30} MultiAgentic Workflow ended. {'*' * 30}\n")

        # Beep to notify that the coding agent has finished
        winsound.Beep(1000, 500)  # frequency=1000 Hz, duration=500 ms


if __name__ == "__main__":
    main()
