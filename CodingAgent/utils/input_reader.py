MULTILINE_START_COMMANDS = {"/multi", ":multi", "multi"}
MULTILINE_END_COMMAND = "/end"


def read_user_query(input_func=input, print_func=print):
    """
    Read a task from the CLI.

    Normal input stays single-line. For multiline prompts, type /multi first,
    paste the prompt, then finish with /end on its own line.
    """

    first_line = input_func("\nYou: ")

    if first_line.strip().lower() not in MULTILINE_START_COMMANDS:
        return first_line

    print_func(
        "Multiline mode. Paste your prompt below, then type /end on its own line."
    )

    lines = []

    while True:
        line = input_func()

        if line.strip().lower() == MULTILINE_END_COMMAND:
            break

        lines.append(line)

    return "\n".join(lines)
