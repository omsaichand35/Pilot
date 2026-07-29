import json
import re


def parse_json_from_llm(content: str) -> dict:
    """
    Safely extract and parse JSON from LLM output.
    Handles markdown code blocks (```json ... ```) and surrounding text.
    """
    if not content:
        raise ValueError("Empty LLM content provided.")

    text = content.strip()

    # Strip markdown code blocks if present
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # Attempt standard JSON parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fallback: extract substring between first '{' and last '}'
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse valid JSON from content: {content[:100]}...")


def _valid_file_objects(items: list) -> list[dict]:
    files = []
    for item in items:
        if not isinstance(item, dict):
            continue
        path = item.get("path")
        file_content = item.get("content")
        if not path or file_content is None:
            continue
        files.append(item)
    return files


def extract_files_robust(content: str) -> list:
    """
    Robustly extract file objects ({'path': ..., 'content': ...}) from LLM output,
    even if the full JSON response was truncated or contains formatting errors.
    """
    files = []
    if not content:
        return files

    # First attempt standard parse
    try:
        data = parse_json_from_llm(content)
        generated = data.get("generated_files", [])
        modified = data.get("modified_files", [])
        return _valid_file_objects(generated + modified)
    except Exception:
        pass

    # Fallback: regex search for file objects {"path": ..., ... "content": ...}
    pattern = r'\{\s*"path"\s*:\s*"([^"]+)"[^{}]*?"content"\s*:\s*"(.*?)"\s*\}'
    matches = re.finditer(pattern, content, re.DOTALL)
    for m in matches:
        path = m.group(1)
        raw_content = m.group(2)
        # Unescape common escaped JSON strings
        try:
            clean_content = json.loads(f'"{raw_content}"')
        except Exception:
            clean_content = raw_content.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')
        files.append({"path": path, "content": clean_content})

    return files
