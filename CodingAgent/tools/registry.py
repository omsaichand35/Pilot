from Agents.CodingAgent.tools.Terminal.environment import get_environment, set_environment
from Agents.CodingAgent.tools.Terminal.filesystem import current_directory, change_directory
from Agents.CodingAgent.tools.Terminal.history import command_history, last_command
from Agents.CodingAgent.tools.Terminal.run import run_command
from Agents.CodingAgent.tools.filesystem.delete import delete_file
from Agents.CodingAgent.tools.filesystem.directory import list_directory, create_directory
from Agents.CodingAgent.tools.filesystem.exists import file_exists, directory_exists
from Agents.CodingAgent.tools.filesystem.move import move_file
from Agents.CodingAgent.tools.filesystem.read import read_file
from Agents.CodingAgent.tools.filesystem.rename import rename_file
from Agents.CodingAgent.tools.filesystem.search import search_files, search_text
from Agents.CodingAgent.tools.filesystem.write import write_file
from Agents.CodingAgent.tools.filesystem.create import create_file
from Agents.CodingAgent.tools.web.search import web_search


FILESYSTEM_TOOLS = [
    read_file,
    write_file,
    create_file,
    delete_file,
    rename_file,
    move_file,
    list_directory,
    create_directory,
    file_exists,
    directory_exists,
    search_files,
    search_text,
]

TERMINAL_TOOLS = [
    run_command,
    current_directory,
    change_directory,
    command_history,
    last_command,
    get_environment,
    set_environment,
]

WEB_TOOLS = [
    web_search,
]

ALL_TOOLS = FILESYSTEM_TOOLS + TERMINAL_TOOLS
