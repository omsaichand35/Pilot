import shutil
import unittest

from langchain_core.messages import AIMessage

from Agents.CodingAgent.Agents.CodeAgent.materialize_files import materialize_coder_files
from Agents.CodingAgent.tools.workspace import Workspace


class TestCoderMaterialization(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.project_name = "_TestMaterializeProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)
        Workspace.create_project(self.project_name)

    def tearDown(self):
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def test_materializes_generated_and_modified_files_before_review(self):
        coder_output = """{
            "status": "success",
            "generated_files": [
                {
                    "path": "src/app.py",
                    "language": "python",
                    "content": "print(\\"hello\\")\\n"
                }
            ],
            "modified_files": [
                {
                    "path": "README.md",
                    "language": "markdown",
                    "content": "# Done\\n"
                }
            ],
            "next_agent": "Reviewer"
        }"""
        state = {
            "messages": [AIMessage(content=coder_output, name="Coder")],
            "next_step": "",
        }

        result = materialize_coder_files(state)

        self.assertEqual(result["next_step"], "Reviewer")
        self.assertEqual(
            (self.project_dir / "src" / "app.py").read_text(encoding="utf-8"),
            'print("hello")\n',
        )
        self.assertEqual(
            (self.project_dir / "README.md").read_text(encoding="utf-8"),
            "# Done\n",
        )

    def test_string_file_entries_route_back_to_coder(self):
        coder_output = """{
            "status": "success",
            "generated_files": [
                "src/css/main.css",
                "src/css/themes.css"
            ],
            "modified_files": [],
            "next_agent": "Coder"
        }"""
        state = {
            "messages": [AIMessage(content=coder_output, name="Coder")],
            "next_step": "",
        }

        result = materialize_coder_files(state)

        self.assertEqual(result["next_step"], "Coder")
        self.assertIn("file paths without full file contents", result["messages"][0].content)

    def test_progress_only_response_routes_back_to_coder(self):
        coder_output = """{
            "status": "IMPLEMENTING",
            "progress": "Creating project structure",
            "generated_files": [],
            "modified_files": [],
            "next_agent": "Coder"
        }"""
        state = {
            "messages": [AIMessage(content=coder_output, name="Coder")],
            "next_step": "",
        }

        result = materialize_coder_files(state)

        self.assertEqual(result["next_step"], "Coder")
        self.assertIn("Progress-only responses are not valid", result["messages"][0].content)


if __name__ == "__main__":
    unittest.main()
