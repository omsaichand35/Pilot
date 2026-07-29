import json
import os
import re
import urllib.parse
import urllib.request

from langchain_core.tools import tool


MAX_RESULTS = 8
USER_AGENT = "CodingAgentResearcher/1.0"


def _result(title: str, url: str, snippet: str, source_type: str = "unknown") -> dict:
    return {
        "title": title.strip(),
        "url": url.strip(),
        "snippet": snippet.strip(),
        "source_type": source_type,
    }


def _source_type(url: str) -> str:
    lowered = url.lower()
    if "github.com" in lowered or "gitlab.com" in lowered:
        return "repo"
    if any(domain in lowered for domain in ("docs.", "readthedocs", "developer.", "api.")):
        return "docs"
    if "stackoverflow.com" in lowered:
        return "qna"
    return "article"


def _http_get(url: str, headers: dict | None = None, timeout: int = 12) -> str:
    request = urllib.request.Request(url, headers=headers or {"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def _brave_search(query: str, max_results: int) -> list[dict]:
    api_key = os.getenv("BRAVE_SEARCH_API_KEY")
    if not api_key:
        return []

    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({
        "q": query,
        "count": min(max_results, MAX_RESULTS),
    })
    body = _http_get(url, headers={
        "Accept": "application/json",
        "X-Subscription-Token": api_key,
        "User-Agent": USER_AGENT,
    })
    data = json.loads(body)
    items = data.get("web", {}).get("results", [])
    return [
        _result(
            item.get("title", ""),
            item.get("url", ""),
            item.get("description", ""),
            _source_type(item.get("url", "")),
        )
        for item in items[:max_results]
    ]


def _duckduckgo_lite_search(query: str, max_results: int) -> list[dict]:
    url = "https://lite.duckduckgo.com/lite/?" + urllib.parse.urlencode({"q": query})
    html = _http_get(url)
    matches = re.findall(
        r'<a rel="nofollow" href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )

    results = []
    for href, title in matches:
        clean_title = re.sub(r"<.*?>", "", title)
        clean_title = clean_title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        parsed = urllib.parse.urlparse(href)
        query_params = urllib.parse.parse_qs(parsed.query)
        target_url = query_params.get("uddg", [href])[0]
        target_url = urllib.parse.unquote(target_url)
        if not clean_title or not target_url.startswith(("http://", "https://")):
            continue
        results.append(_result(clean_title, target_url, "", _source_type(target_url)))
        if len(results) >= max_results:
            break
    return results


@tool
def web_search(query: str, max_results: int = 5) -> dict:
    """
    Search the web for external documentation, repository examples, current APIs, or unfamiliar topics.
    """
    max_results = max(1, min(int(max_results or 5), MAX_RESULTS))

    try:
        results = _brave_search(query, max_results)
        provider = "brave"
        if not results:
            results = _duckduckgo_lite_search(query, max_results)
            provider = "duckduckgo_lite"

        return {
            "success": True,
            "provider": provider,
            "query": query,
            "results": results[:max_results],
            "error": "",
        }
    except Exception as exc:
        return {
            "success": False,
            "provider": "unavailable",
            "query": query,
            "results": [],
            "error": str(exc),
        }
