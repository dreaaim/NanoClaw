"""Tool registry"""

from typing import Dict, Any, List, Optional, Set
from .base import BaseTool


class DuplicateToolError(Exception):
    """Raised when attempting to register a tool with a duplicate name"""
    pass


class ToolNotFoundError(Exception):
    """Raised when a requested tool is not found"""
    pass


class ToolRegistry:
    """Registry for managing tools"""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._categories: Dict[str, Set[str]] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool"""
        if tool.name in self._tools:
            raise DuplicateToolError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool
        if tool.category:
            if tool.category not in self._categories:
                self._categories[tool.category] = set()
            self._categories[tool.category].add(tool.name)

    def unregister(self, name: str) -> bool:
        """Unregister a tool by name"""
        if name not in self._tools:
            return False
        tool = self._tools[name]
        if tool.category and tool.category in self._categories:
            self._categories[tool.category].discard(name)
            if not self._categories[tool.category]:
                del self._categories[tool.category]
        del self._tools[name]
        return True

    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name"""
        return self._tools.get(name)

    def get_or_raise(self, name: str) -> BaseTool:
        """Get a tool by name or raise ToolNotFoundError"""
        tool = self.get(name)
        if tool is None:
            raise ToolNotFoundError(f"Tool '{name}' not found")
        return tool

    def list_all(self) -> List[BaseTool]:
        """List all registered tools"""
        return list(self._tools.values())

    def list_by_category(self, category: str) -> List[BaseTool]:
        """List tools by category"""
        tool_names = self._categories.get(category, set())
        return [self._tools[name] for name in tool_names if name in self._tools]

    def list_categories(self) -> List[str]:
        """List all available categories"""
        return list(self._categories.keys())

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """Get OpenAI-style schemas for all tools"""
        return [tool.get_schema() for tool in self._tools.values()]

    def get_schemas_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get OpenAI-style schemas for tools in a category"""
        return [tool.get_schema() for tool in self.list_by_category(category)]

    def search(self, query: str) -> List[BaseTool]:
        """Search tools by name or description"""
        query_lower = query.lower()
        results = []
        for tool in self._tools.values():
            if query_lower in tool.name.lower() or query_lower in tool.description.lower():
                results.append(tool)
        return results

    def clear(self) -> None:
        """Clear all registered tools"""
        self._tools.clear()
        self._categories.clear()

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools
