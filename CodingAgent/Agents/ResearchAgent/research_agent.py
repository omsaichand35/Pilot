import json
import re
from pathlib import Path

from langchain_core.messages import AIMessage

from Agents.CodingAgent.Agents.AnalysisAgent.analysis_agent import (
    _project_files,
    _relative,
    _requested_project_root,
)
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.tools.Terminal.session import terminal_session


FS_MARKER = "__RESEARCHER_FILESYSTEM_SCAN__"
WEB_MARKER = "__RESEARCHER_WEB_SEARCH__"
MAX_RELEVANT_FILES = 30
MAX_PATTERN_FILES = 12
MAX_SNIPPET_CHARS = 1200

DOC_NAMES = {"readme.md", "readme.txt", "requirements.txt", "pyproject.toml", "package.json"}
CONFIG_SUFFIXES = {".toml", ".json", ".yaml", ".yml", ".ini", ".cfg"}
SOURCE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".md"}
BUILD_WORDS = {
    "build",
    "create",
    "make",
    "add",
    "implement",
    "update",
    "modify",
    "change",
    "fix",
    "refactor",
}
DESIGN_WORDS = {
    "ui",
    "ux",
    "design",
    "interface",
    "screen",
    "page",
    "website",
    "mobile",
    "desktop",
    "responsive",
    "css",
    "html",
    "vanilla js",
    "frontend",
    "front-end",
    "portfolio",
    "dashboard",
    "landing",
}
ANALYZE_WORDS = {"analyze", "analyse", "debug", "inspect", "runtime", "syntax", "error"}
WEB_REQUEST_WORDS = {
    "web",
    "internet",
    "online",
    "latest",
    "current",
    "recent",
    "docs",
    "documentation",
    "github",
    "gitlab",
    "repository",
    "repo",
    "examples",
    "external",
    "api",
    "library",
    "package",
    "version",
}
KNOWLEDGE_GAP_PHRASES = {
    "how to",
    "how do",
    "correctly use",
    "best practice",
    "what is",
    "what are",
    "doesn't know",
    "does not know",
}
QUERY_STOP_WORDS = {
    "the",
    "this",
    "that",
    "with",
    "from",
    "into",
    "then",
    "before",
    "after",
    "make",
    "add",
    "build",
    "create",
    "project",
    "code",
    "files",
    "folder",
    "workspace",
    "research",
    "summarize",
    "summary",
    "understand",
}


def _latest_user_text(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "type", "") == "human":
            return str(getattr(message, "content", ""))
    return ""


def _last_researcher_content(state: CodeState) -> str:
    for message in reversed(state["messages"]):
        if getattr(message, "name", "") == "Researcher":
            return str(getattr(message, "content", ""))
    return ""


def _has_researcher_marker(state: CodeState, marker: str) -> bool:
    return any(
        getattr(message, "name", "") == "Researcher" and marker in str(getattr(message, "content", ""))
        for message in state["messages"]
    )


def _messages_after_last_researcher_marker(state: CodeState, marker: str) -> list:
    messages = list(state["messages"])
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if getattr(message, "name", "") == "Researcher" and marker in str(getattr(message, "content", "")):
            return messages[index + 1:]
    return []


def _parse_tool_payload(content: str) -> dict:
    if not content:
        return {}
    try:
        return json.loads(content)
    except Exception:
        return {"success": False, "provider": "unknown", "query": "", "results": [], "error": content}


def _path_score(path: Path, root: Path, user_text: str) -> int:
    relative = _relative(root, path).lower()
    lowered = user_text.lower()
    tokens = {token for token in re.findall(r"[a-zA-Z0-9_]+", lowered) if len(token) >= 3}

    score = 0
    if path.name.lower() in DOC_NAMES:
        score += 8
    if path.suffix.lower() in CONFIG_SUFFIXES:
        score += 5
    if path.suffix.lower() in SOURCE_SUFFIXES:
        score += 2
    if path.name.lower() in {"main.py", "app.py", "index.html", "script.js", "style.css"}:
        score += 4
    for token in tokens:
        if token in relative:
            score += 3
    return score


def _read_short(path: Path) -> str:
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return ""
    content = content.strip()
    if len(content) > MAX_SNIPPET_CHARS:
        return content[:MAX_SNIPPET_CHARS] + "\n..."
    return content


def _file_role(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if name in DOC_NAMES:
        return "documentation"
    if suffix in CONFIG_SUFFIXES:
        return "configuration"
    if name in {"main.py", "app.py", "index.html"}:
        return "entrypoint"
    if suffix in {".py", ".js", ".ts", ".tsx", ".jsx"}:
        return "source"
    if suffix in {".html", ".css"}:
        return "frontend"
    return "project_file"


def _summarize_patterns(root: Path, files: list[Path]) -> list[dict]:
    patterns = []
    for path in files[:MAX_PATTERN_FILES]:
        snippet = _read_short(path)
        if not snippet:
            continue
        patterns.append({
            "path": _relative(root, path),
            "role": _file_role(path),
            "snippet": snippet,
        })
    return patterns


def _select_next_agent(user_text: str) -> str:
    lowered = user_text.lower()
    if any(word in lowered for word in ANALYZE_WORDS):
        return "Analyzer"
    if any(word in lowered for word in DESIGN_WORDS):
        return "Designer"
    if any(word in lowered for word in BUILD_WORDS):
        return "Planner"
    return "FINISH"


def _local_context_text(root: Path, files: list[Path]) -> str:
    chunks = []
    for path in files[:MAX_RELEVANT_FILES]:
        chunks.append(_relative(root, path).lower())
        if path.name.lower() in DOC_NAMES:
            chunks.append(_read_short(path).lower())
    return "\n".join(chunks)


def _query_terms(user_text: str) -> list[str]:
    terms = []
    for token in re.findall(r"[A-Za-z][A-Za-z0-9_.-]{2,}", user_text):
        lowered = token.lower()
        if lowered in QUERY_STOP_WORDS:
            continue
        terms.append(token)
    return terms[:10]


def _knowledge_gaps(user_text: str, root: Path, relevant_files: list[Path]) -> list[dict]:
    lowered = user_text.lower()
    local_text = _local_context_text(root, relevant_files)
    explicit_web = any(word in lowered for word in WEB_REQUEST_WORDS)
    usage_question = any(phrase in lowered for phrase in KNOWLEDGE_GAP_PHRASES)
    query_terms = _query_terms(user_text)
    unknown_terms = [
        term for term in query_terms
        if term.lower() not in local_text and term.lower() not in BUILD_WORDS and term.lower() not in ANALYZE_WORDS
    ]

    gaps = []
    if explicit_web:
        gaps.append({
            "topic": "External or current information requested",
            "reason": "The user asked for web, docs, repository, current, or external information.",
            "query": user_text.strip(),
        })
    elif usage_question and query_terms:
        gaps.append({
            "topic": "API or usage guidance",
            "reason": "The request asks how to use something correctly, which may require external documentation.",
            "query": " ".join(query_terms) + " official documentation examples",
        })
    elif unknown_terms and not relevant_files:
        gaps.append({
            "topic": "Unknown project/topic terms",
            "reason": "The local project context did not reveal matching files or documentation.",
            "query": " ".join(unknown_terms),
        })

    return gaps[:3]


def _web_results(state: CodeState) -> list[dict]:
    results = []
    for message in _messages_after_last_researcher_marker(state, WEB_MARKER):
        payload = _parse_tool_payload(str(getattr(message, "content", "")))
        if "query" not in payload and "results" not in payload:
            continue
        results.append({
            "query": payload.get("query", ""),
            "success": bool(payload.get("success")),
            "provider": payload.get("provider", ""),
            "results": payload.get("results", []),
            "error": payload.get("error", ""),
        })
    return results


def research_agent(state: CodeState) -> dict:
    """Collect concise project context for downstream agents."""
    root = _requested_project_root(state)
    terminal_session.cwd = root

    if not _has_researcher_marker(state, FS_MARKER):
        return {
            "messages": [AIMessage(
                content=FS_MARKER,
                name="Researcher",
                tool_calls=[{
                    "name": "list_directory",
                    "args": {"path": "."},
                    "id": "researcher_filesystem_scan",
                }],
            )],
            "next_step": "Researcher",
        }

    user_text = _latest_user_text(state)
    files = _project_files(root)
    ranked_files = sorted(
        files,
        key=lambda path: (_path_score(path, root, user_text), -len(_relative(root, path))),
        reverse=True,
    )
    relevant_files = ranked_files[:MAX_RELEVANT_FILES]
    docs = [path for path in files if path.name.lower() in DOC_NAMES]
    configs = [path for path in files if path.suffix.lower() in CONFIG_SUFFIXES]
    entrypoints = [
        path for path in files
        if path.name.lower() in {"main.py", "app.py", "index.html", "manage.py"}
    ]
    directories = sorted({
        str(path.parent.relative_to(root)).replace("\\", "/")
        for path in files
        if path.parent != root
    })
    knowledge_gaps = _knowledge_gaps(user_text, root, relevant_files)

    if knowledge_gaps and not _has_researcher_marker(state, WEB_MARKER):
        return {
            "messages": [AIMessage(
                content=WEB_MARKER,
                name="Researcher",
                tool_calls=[
                    {
                        "name": "web_search",
                        "args": {"query": gap["query"], "max_results": 5},
                        "id": f"researcher_web_search_{index}",
                    }
                    for index, gap in enumerate(knowledge_gaps, start=1)
                ],
            )],
            "next_step": "Researcher",
        }

    web_research = _web_results(state)
    local_context = {
        "directories": directories[:40],
        "documentation": [_relative(root, path) for path in docs],
        "configuration": [_relative(root, path) for path in configs],
        "entrypoints": [_relative(root, path) for path in entrypoints],
        "relevant_files": [
            {
                "path": _relative(root, path),
                "role": _file_role(path),
                "score": _path_score(path, root, user_text),
            }
            for path in relevant_files
        ],
        "existing_patterns": _summarize_patterns(root, relevant_files),
    }

    payload = {
        "status": "RESEARCHED",
        "summary": f"Collected context from {len(files)} files in {root}.",
        "project_root": str(root),
        "local_context": local_context,
        "directories": local_context["directories"],
        "documentation": local_context["documentation"],
        "configuration": local_context["configuration"],
        "entrypoints": local_context["entrypoints"],
        "relevant_files": local_context["relevant_files"],
        "existing_patterns": local_context["existing_patterns"],
        "knowledge_gaps": knowledge_gaps,
        "web_research": web_research,
        "handoff": (
            "Use this context to preserve the existing project structure, naming, "
            "file organization, dependencies, and implementation style. Treat web results "
            "as supporting evidence for external APIs or unfamiliar topics."
        ),
        "next_agent": _select_next_agent(user_text),
    }

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="Researcher")],
        "next_step": payload["next_agent"],
    }
