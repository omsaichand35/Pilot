import shutil
import unittest
from pathlib import Path

from Agents.CodingAgent.tools.workspace import Workspace


class TestWorkspaceGeneric(unittest.TestCase):

    def setUp(self):
        Workspace.initialize()
        self.test_project_name = "_TestGenericProject"
        self.project_dir = Workspace.PROJECTS_DIR / self.test_project_name
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def tearDown(self):
        if self.project_dir.exists():
            shutil.rmtree(self.project_dir)

    def test_create_project_no_hardcoded_folders(self):
        project = Workspace.create_project(self.test_project_name)
        self.assertTrue(project.exists())
        self.assertEqual(Workspace.current_project, self.test_project_name)
        
        # Verify hardcoded folders like src, tests, docs, assets are NOT created by default
        self.assertFalse((project / "src").exists())
        self.assertFalse((project / "tests").exists())
        self.assertFalse((project / "docs").exists())
        self.assertFalse((project / "assets").exists())

    def test_apply_blueprint_list_of_paths(self):
        Workspace.create_project(self.test_project_name)
        structure = ["app", "app/routes", "config"]
        Workspace.apply_blueprint(structure)

        self.assertTrue((self.project_dir / "app").is_dir())
        self.assertTrue((self.project_dir / "app" / "routes").is_dir())
        self.assertTrue((self.project_dir / "config").is_dir())

    def test_apply_blueprint_declarative_artifacts(self):
        Workspace.create_project(self.test_project_name)
        blueprint = {
            "structure": [
                {"type": "directory", "path": "backend/api"},
                {"type": "directory", "path": "frontend/src"},
                {"type": "file", "path": "README.md", "content": "# HospitalOS"},
                {"type": "file", "path": "backend/main.py", "content": "# Entrypoint"}
            ]
        }
        Workspace.apply_blueprint(blueprint)

        self.assertTrue((self.project_dir / "backend" / "api").is_dir())
        self.assertTrue((self.project_dir / "frontend" / "src").is_dir())
        
        readme = self.project_dir / "README.md"
        self.assertTrue(readme.is_file())
        self.assertEqual(readme.read_text(encoding="utf-8"), "# HospitalOS")

        main_py = self.project_dir / "backend" / "main.py"
        self.assertTrue(main_py.is_file())
        self.assertEqual(main_py.read_text(encoding="utf-8"), "# Entrypoint")

    def test_resolve_security_traversal(self):
        Workspace.create_project(self.test_project_name)
        with self.assertRaises(PermissionError):
            Workspace.resolve("../../outside.py")

    def test_resolve_accepts_absolute_path_inside_project(self):
        Workspace.create_project(self.test_project_name)
        absolute = self.project_dir / "src" / "app.js"
        resolved = Workspace.resolve(absolute)
        self.assertEqual(resolved, absolute.resolve())

    def test_resolve_strips_project_prefixed_paths(self):
        Workspace.create_project(self.test_project_name)
        resolved = Workspace.resolve(f"{self.test_project_name}/src/app.js")
        self.assertEqual(resolved, (self.project_dir / "src" / "app.js").resolve())


if __name__ == "__main__":
    unittest.main()
