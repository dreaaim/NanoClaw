"""File Search Tool - Search files by content and path"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass, field
from threading import RLock

from .base import BaseTool


@dataclass
class IndexedFile:
    """Represents an indexed file"""
    path: str
    content: str
    lines: List[str] = field(default_factory=list)
    size: int = 0
    indexed_at: float = 0.0

    def __post_init__(self):
        if not self.lines and self.content:
            self.lines = self.content.splitlines(keepends=True)


@dataclass
class SearchResult:
    """Represents a search result"""
    file_path: str
    matches: List[Dict[str, Any]]
    total_matches: int
    score: float = 0.0


class FileIndexer:
    """Index manager for files"""

    def __init__(self):
        self._index: Dict[str, IndexedFile] = {}
        self._lock = RLock()
        self._file_extensions: Set[str] = {".txt", ".py", ".md", ".json", ".yaml", ".yml", ".xml", ".html", ".css", ".js", ".ts", ".tsx", ".jsx"}

    @property
    def indexed_files(self) -> Dict[str, IndexedFile]:
        return self._index

    def add_file(self, file_path: str, content: Optional[str] = None) -> bool:
        """
        Add a file to the index

        Args:
            file_path: Path to the file
            content: Optional content (if not provided, will read from file)

        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            try:
                if content is None:
                    if not os.path.exists(file_path):
                        return False
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                indexed_file = IndexedFile(
                    path=file_path,
                    content=content,
                    size=len(content),
                )
                self._index[file_path] = indexed_file
                return True

            except Exception:
                return False

    def add_files_from_directory(
        self,
        directory: str,
        recursive: bool = True,
        extensions: Optional[Set[str]] = None,
        exclude_dirs: Optional[Set[str]] = None,
    ) -> Dict[str, bool]:
        """
        Add all files from a directory to the index

        Args:
            directory: Directory path
            recursive: Whether to search recursively
            extensions: File extensions to include (e.g., {".py", ".txt"})
            exclude_dirs: Directories to exclude

        Returns:
            Dict mapping file paths to success status
        """
        results = {}
        search_extensions = extensions or self._file_extensions
        exclude_set = exclude_dirs or {".git", "__pycache__", "node_modules", ".venv", "venv"}

        try:
            dir_path = Path(directory)
            if not dir_path.exists():
                return results

            if recursive:
                pattern = "**/*"
            else:
                pattern = "*"

            for file_path in dir_path.glob(pattern):
                if file_path.is_file():
                    suffix = file_path.suffix.lower()
                    if suffix in search_extensions:
                        relative_path = str(file_path)

                        should_exclude = False
                        for part in file_path.parts:
                            if part in exclude_dirs:
                                should_exclude = True
                                break

                        if not should_exclude:
                            results[relative_path] = self.add_file(str(file_path))

        except Exception:
            pass

        return results

    def remove_file(self, file_path: str) -> bool:
        """Remove a file from the index"""
        with self._lock:
            if file_path in self._index:
                del self._index[file_path]
                return True
            return False

    def get_file(self, file_path: str) -> Optional[IndexedFile]:
        """Get an indexed file"""
        return self._index.get(file_path)

    def list_indexed_files(self) -> List[str]:
        """List all indexed file paths"""
        return list(self._index.keys())

    def clear(self) -> None:
        """Clear the index"""
        with self._lock:
            self._index.clear()

    def __len__(self) -> int:
        return len(self._index)


class FileSearchTool(BaseTool):
    """File search tool for searching indexed files"""

    def __init__(
        self,
        name: str = "file_search",
        description: str = "Search files by content or path pattern",
        indexer: Optional[FileIndexer] = None,
        category: Optional[str] = "utility",
    ):
        super().__init__(name, description, category)
        self._indexer = indexer or FileIndexer()
        self._default_context_lines = 2

    @property
    def indexer(self) -> FileIndexer:
        return self._indexer

    def add_file(self, file_path: str, content: Optional[str] = None) -> bool:
        """Add a file to the search index"""
        return self._indexer.add_file(file_path, content)

    def add_files_from_directory(
        self,
        directory: str,
        recursive: bool = True,
        extensions: Optional[Set[str]] = None,
    ) -> Dict[str, bool]:
        """Add files from directory to index"""
        return self._indexer.add_files_from_directory(directory, recursive, extensions)

    def search(
        self,
        query: str,
        mode: str = "content",
        case_sensitive: bool = False,
        max_results: int = 10,
        context_lines: int = 2,
    ) -> List[SearchResult]:
        """
        Search indexed files

        Args:
            query: Search query (content or path pattern)
            mode: Search mode - "content", "path", or "both"
            case_sensitive: Whether to perform case-sensitive search
            max_results: Maximum number of results to return
            context_lines: Number of context lines to include

        Returns:
            List of search results
        """
        results: List[SearchResult] = []

        for file_path, indexed_file in self._indexer.indexed_files.items():
            matches: List[Dict[str, Any]] = []

            if mode in ("content", "both"):
                search_content = indexed_file.content
                if not case_sensitive:
                    search_content = search_content.lower()
                    query_lower = query.lower()
                else:
                    query_lower = query

                if query_lower in search_content:
                    lines = indexed_file.lines
                    for line_num, line in enumerate(lines, start=1):
                        search_line = line if case_sensitive else line.lower()
                        if query_lower in search_line:
                            start_idx = max(0, line_num - context_lines - 1)
                            end_idx = min(len(lines), line_num + context_lines)

                            context = "".join(lines[start_idx:end_idx])

                            matches.append({
                                "line_number": line_num,
                                "content": line.strip(),
                                "context": context,
                            })

            if mode in ("path", "both"):
                search_path = file_path if case_sensitive else file_path.lower()
                query_path = query if case_sensitive else query.lower()

                if query_path in search_path:
                    pattern_matches = re.finditer(
                        re.escape(query_path),
                        search_path,
                    )
                    for match in pattern_matches:
                        matches.append({
                            "line_number": 0,
                            "content": file_path,
                            "context": "",
                            "match_type": "path",
                        })

            if matches:
                score = len(matches) / (len(query) + 1)
                results.append(SearchResult(
                    file_path=file_path,
                    matches=matches,
                    total_matches=len(matches),
                    score=score,
                ))

        results.sort(key=lambda x: x.score, reverse=True)
        return results[:max_results]

    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Execute file search

        Args:
            query: Search query
            mode: Search mode - "content", "path", or "both" (default: "content")
            case_sensitive: Whether to perform case-sensitive search (default: False)
            max_results: Maximum number of results (default: 10)
            context_lines: Number of context lines (default: 2)

        Returns:
            Dict containing search results
        """
        query = kwargs.get("query", "")
        mode = kwargs.get("mode", "content")
        case_sensitive = kwargs.get("case_sensitive", False)
        max_results = kwargs.get("max_results", 10)
        context_lines = kwargs.get("context_lines", 2)

        if not query:
            return {
                "success": False,
                "error": "Query is required",
            }

        results = self.search(
            query=query,
            mode=mode,
            case_sensitive=case_sensitive,
            max_results=max_results,
            context_lines=context_lines,
        )

        return {
            "success": True,
            "query": query,
            "total_results": len(results),
            "results": [
                {
                    "file_path": r.file_path,
                    "matches": r.matches,
                    "total_matches": r.total_matches,
                    "score": r.score,
                }
                for r in results
            ],
        }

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
                            "description": "Search query (content or path pattern)",
                        },
                        "mode": {
                            "type": "string",
                            "description": "Search mode: 'content' (search file contents), 'path' (search file paths), or 'both'",
                            "enum": ["content", "path", "both"],
                            "default": "content",
                        },
                        "case_sensitive": {
                            "type": "boolean",
                            "description": "Whether to perform case-sensitive search",
                            "default": False,
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": 10,
                        },
                        "context_lines": {
                            "type": "integer",
                            "description": "Number of context lines to include for each match",
                            "default": 2,
                        },
                    },
                    "required": ["query"],
                },
            },
        }

    def reset(self) -> None:
        """Clear the search index"""
        self._indexer.clear()

    def get_indexed_files(self) -> List[str]:
        """Get list of indexed file paths"""
        return self._indexer.list_indexed_files()
