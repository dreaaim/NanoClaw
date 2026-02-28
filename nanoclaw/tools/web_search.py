"""Web search tool"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx
from .base import BaseTool


@dataclass
class SearchResult:
    """Search result data class"""
    title: str
    url: str
    snippet: str


class SearchEngine:
    """Search engine interface"""

    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        """Perform search and return results"""
        raise NotImplementedError


class GoogleSearchEngine(SearchEngine):
    """Google search engine implementation"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        if not self.api_key:
            raise ValueError("Google API key is required")
        url = "https://customsearch.googleapis.com/customsearch/v1"
        params = {
            "key": self.api_key,
            "cx": self.api_key,
            "q": query,
            "num": min(limit, 10)
        }
        headers = {}
        with httpx.Client() as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
            results = []
            for item in data.get("items", [])[:limit]:
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", "")
                ))
            return results


class DuckDuckGoSearchEngine(SearchEngine):
    """DuckDuckGo search engine implementation"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1"
        }
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        with httpx.Client() as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
            results = []
            for item in data.get("RelatedTopics", [])[:limit]:
                if "Text" in item and "FirstURL" in item:
                    results.append(SearchResult(
                        title=item.get("Text", "").split(" - ")[0],
                        url=item.get("FirstURL", ""),
                        snippet=item.get("Text", "")
                    ))
            return results


class BingSearchEngine(SearchEngine):
    """Bing search engine implementation"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        if not self.api_key:
            raise ValueError("Bing API key is required")
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {"Ocp-Apim-Subscription-Key": self.api_key}
        params = {
            "q": query,
            "count": min(limit, 50)
        }
        with httpx.Client() as client:
            response = client.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            results = []
            for item in data.get("webPages", {}).get("value", [])[:limit]:
                results.append(SearchResult(
                    title=item.get("name", ""),
                    url=item.get("url", ""),
                    snippet=item.get("snippet", "")
                ))
            return results


class WebSearchTool(BaseTool):
    """Web search tool with multiple search engine support"""

    def __init__(
        self,
        engine: str = "duckduckgo",
        api_key: Optional[str] = None,
        default_limit: int = 10,
        **kwargs
    ):
        super().__init__(
            name="web_search",
            description="Search the web for information using multiple search engines. Returns structured results with title, URL, and snippet.",
            category="information"
        )
        self._engine_name = engine
        self._api_key = api_key
        self._default_limit = default_limit
        self._search_engine = self._create_search_engine(engine, api_key)

    def _create_search_engine(self, engine: str, api_key: Optional[str]) -> SearchEngine:
        """Create search engine instance based on name"""
        engines = {
            "google": GoogleSearchEngine,
            "duckduckgo": DuckDuckGoSearchEngine,
            "bing": BingSearchEngine
        }
        if engine.lower() not in engines:
            raise ValueError(f"Unsupported search engine: {engine}. Supported: {list(engines.keys())}")
        return engines[engine.lower()](api_key)

    def execute(self, query: str, limit: Optional[int] = None, **kwargs) -> List[Dict[str, Any]]:
        """Execute web search"""
        if not query:
            raise ValueError("Query cannot be empty")
        limit = limit or self._default_limit
        results = self._search_engine.search(query, limit)
        return [
            {
                "title": r.title,
                "url": r.url,
                "snippet": r.snippet
            }
            for r in results
        ]

    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query string"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": self._default_limit
                        }
                    },
                    "required": ["query"]
                }
            }
        }
