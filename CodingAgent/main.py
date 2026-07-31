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
            "next_step": "",
            # File-by-file pipeline defaults
            "file_queue": [],
            "current_file": "",
            "file_retry_count": 0,
        }

        print(f"\n{'*' * 30} MultiAgentic Workflow started. {'*' * 30}\n")

        print(
            f"Project Info:\n"
            f"\tModel Name : {llm.model_name}\n"
            f"\tProject    : {Workspace.current_project}\n"
            f"\tTask       : {query}"
        )

        config = {"recursion_limit": 10000}
        try:
            for event in app.stream(state, config):

                for node_name, node_output in event.items():

                    print(f"\n{'=' * 60}")
                    print(f"Route -> {node_name}")
                    print(f"{'=' * 60}\n")

                    if "messages" in node_output:

                        latest_message = node_output["messages"][-1]
                        
                        content_str = str(latest_message.content)
                        if len(content_str) > 1000:
                            print(content_str[:1000] + f"\n... [content truncated, total length: {len(content_str)} chars]")
                        else:
                            print(content_str)

                    if "next_step" in node_output:

                        print(f"Next Step: {node_output['next_step']}")

            print(f"\n{'*' * 30} MultiAgentic Workflow ended. {'*' * 30}\n")
        except Exception as e:
            print(f"\n[!] Workflow terminated early: {e}\n")

        # Beep to notify that the coding agent has finished
        winsound.Beep(1000, 500)  # frequency=1000 Hz, duration=500 ms


if __name__ == "__main__":
    main()
