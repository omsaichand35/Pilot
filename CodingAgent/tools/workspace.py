from pathlib import Path


class Workspace:
    """
    Manages the agent workspace.
    All filesystem operations must go through this class.
    """

    ROOT = Path(__file__).resolve().parents[1] / "workspace"

    PROJECTS_DIR = ROOT / "projects"
    LOGS_DIR = ROOT / "logs"
    TEMP_DIR = ROOT / "temp"
    ARTIFACTS_DIR = ROOT / "artifacts"

    current_project = None

    @classmethod
    def initialize(cls):
        """Create the workspace structure."""

        cls.ROOT.mkdir(parents=True, exist_ok=True)
        cls.PROJECTS_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)
        cls.TEMP_DIR.mkdir(exist_ok=True)
        cls.ARTIFACTS_DIR.mkdir(exist_ok=True)

    @classmethod
    def create_project(cls, project_name: str, structure: list | dict | None = None):
        """
        Create a new project workspace.
        """

        project = cls.PROJECTS_DIR / project_name

        project.mkdir(parents=True, exist_ok=True)

        cls.current_project = project_name

        if structure:
            cls.apply_blueprint(structure)

        return project

    @classmethod
    def apply_blueprint(cls, blueprint: list | dict):
        """
        Translates a declarative project blueprint into filesystem elements.
        Supports:
        - List of path strings (created as directories)
        - List of artifact dicts with type ('directory' | 'file'), path, and optional content
        - Dict wrapper with 'structure' or 'artifacts' key
        """
        if isinstance(blueprint, dict):
            items = blueprint.get("structure") or blueprint.get("artifacts") or []
        elif isinstance(blueprint, list):
            items = blueprint
        else:
            items = []

        for item in items:
            if isinstance(item, str):
                target_path = cls.resolve(item)
                target_path.mkdir(parents=True, exist_ok=True)
            elif isinstance(item, dict):
                item_type = item.get("type", "directory")
                item_path = item.get("path")
                if not item_path:
                    continue
                target_path = cls.resolve(item_path)
                if item_type == "directory":
                    target_path.mkdir(parents=True, exist_ok=True)
                elif item_type == "file":
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    content = item.get("content", "")
                    target_path.write_text(content, encoding="utf-8")

    @classmethod
    def open_project(cls, project_name: str):
        """
        Open an existing project.
        """

        project = cls.PROJECTS_DIR / project_name

        if not project.exists():
            raise FileNotFoundError(
                f"Project '{project_name}' does not exist."
            )

        cls.current_project = project_name

        return project

    @classmethod
    def get_project_root(cls):

        if cls.current_project is None:
            raise RuntimeError("No active project.")

        return cls.PROJECTS_DIR / cls.current_project

    @classmethod
    def normalize_relative_path(cls, path: str | Path) -> str:
        """
        Normalize common LLM-produced project paths into project-relative paths.

        Accepts:
        - "src/app.js"
        - "DefaultProject/src/app.js"
        - "workspace/projects/DefaultProject/src/app.js"
        - absolute paths already inside the active project
        """

        project_root = cls.get_project_root().resolve()
        raw_path = Path(path)

        if raw_path.is_absolute():
            resolved = raw_path.resolve()
            if project_root not in resolved.parents and resolved != project_root:
                raise PermissionError(
                    "Access outside the current project is not allowed."
                )
            if resolved == project_root:
                return "."
            return resolved.relative_to(project_root).as_posix()

        normalized = str(path).replace("\\", "/").strip()
        normalized = normalized.lstrip("/")

        marker = f"workspace/projects/{cls.current_project}/".lower()
        lowered = normalized.lower()
        if marker in lowered:
            start = lowered.index(marker) + len(marker)
            normalized = normalized[start:]
        elif normalized == cls.current_project:
            normalized = "."
        elif normalized.startswith(f"{cls.current_project}/"):
            normalized = normalized[len(cls.current_project) + 1:]

        return normalized or "."

    @classmethod
    def resolve(cls, relative_path: str | Path) -> Path:
        """
        Resolve a path inside the current project.
        Prevents directory traversal.
        """

        project_root = cls.get_project_root()
        normalized_path = cls.normalize_relative_path(relative_path)
        path = (project_root / normalized_path).resolve()

        if project_root.resolve() not in path.parents and path != project_root.resolve():
            raise PermissionError(
                "Access outside the current project is not allowed."
            )

        return path
