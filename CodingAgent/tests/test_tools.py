import unittest
from Agents.CodingAgent.tools.registry import ALL_TOOLS, TERMINAL_TOOLS, FILESYSTEM_TOOLS
from Agents.CodingAgent.tools.Terminal.run import run_command
from Agents.CodingAgent.tools.Terminal.filesystem import current_directory
from Agents.CodingAgent.tools.filesystem.directory import create_directory
from Agents.CodingAgent.tools.filesystem.search import search_text
from Agents.CodingAgent.tools.workspace import Workspace


class TestTerminalToolsIntegration(unittest.TestCase):

    def test_all_tools_contains_filesystem_and_terminal(self):
        self.assertGreater(len(ALL_TOOLS), len(FILESYSTEM_TOOLS))
        tool_names = {t.name for t in ALL_TOOLS}
        self.assertIn("run_command", tool_names)
        self.assertIn("current_directory", tool_names)
        self.assertIn("write_file", tool_names)

    def test_run_command_execution(self):
        res = run_command.invoke({"command": "echo Hello Terminal Tools"})
        self.assertTrue(res.get("success"))
        self.assertIn("Hello Terminal Tools", res.get("stdout"))

    def test_current_directory_execution(self):
        res = current_directory.invoke({})
        self.assertIn("cwd", res)

    def test_filesystem_tool_returns_error_for_outside_absolute_path(self):
        Workspace.initialize()
        Workspace.create_project("_TestToolSecurityProject")

        result = create_directory.invoke({"path": "C:/outside-nebulaos-test"})

        self.assertIn("Error:", result)
        self.assertIn("outside the current project", result)

    def test_filesystem_tool_accepts_absolute_path_inside_project(self):
        Workspace.initialize()
        Workspace.create_project("_TestToolSecurityProject")
        target = Workspace.get_project_root() / "src" / "js"

        result = create_directory.invoke({"path": str(target)})

        self.assertIn("Created directory", result)
        self.assertTrue(target.is_dir())

    def test_search_text_uses_workspace_root(self):
        Workspace.initialize()
        Workspace.create_project("_TestToolSecurityProject")
        target = Workspace.resolve("README.md")
        target.write_text("NebulaOS", encoding="utf-8")

        result = search_text.invoke({"root": ".", "text": "NebulaOS"})

        self.assertTrue(any("README.md" in match for match in result))


if __name__ == "__main__":
    unittest.main()
