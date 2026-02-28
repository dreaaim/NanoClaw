"""Tool decorator for converting Python functions to tools"""

import functools
import inspect
from typing import Any, Callable, Dict, Optional, get_type_hints

from .base import BaseTool
from .registry import ToolRegistry


class FunctionTool(BaseTool):
    """Tool wrapper for Python functions"""

    def __init__(
        self,
        name: str,
        description: str,
        func: Callable,
        category: Optional[str] = None,
    ):
        super().__init__(name, description, category)
        self._func = func
        self._signature = inspect.signature(func)
        self._type_hints = self._get_type_hints()

    def _get_type_hints(self) -> Dict[str, Any]:
        try:
            return get_type_hints(self._func)
        except Exception:
            return {}

    def execute(self, **kwargs) -> Any:
        return self._func(**kwargs)

    def get_schema(self) -> Dict[str, Any]:
        parameters = {"type": "object", "properties": {}, "required": []}

        for param_name, param in self._signature.parameters.items():
            if param_name in ("self", "cls"):
                continue

            param_type = "string"
            if param.annotation != inspect.Parameter.empty:
                type_mapping = {
                    str: "string",
                    int: "integer",
                    float: "number",
                    bool: "boolean",
                    list: "array",
                    dict: "object",
                }
                param_type = type_mapping.get(param.annotation, "string")

            param_info = {"type": param_type}

            if param.default != inspect.Parameter.empty:
                param_info["default"] = param.default

            parameters["properties"][param_name] = param_info

            if param.default == inspect.Parameter.empty:
                parameters["required"].append(param_name)

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": parameters,
            },
        }


_global_registry: Optional[ToolRegistry] = None


def get_global_registry() -> ToolRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry


def tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    category: Optional[str] = None,
    registry: Optional[ToolRegistry] = None,
) -> Callable[[Callable], FunctionTool]:
    """Decorator to convert a Python function into a FunctionTool"""

    def decorator(func: Callable) -> FunctionTool:
        tool_name = name or func.__name__
        tool_description = description or func.__doc__ or ""

        wrapped = FunctionTool(
            name=tool_name,
            description=tool_description.strip() if tool_description else "",
            func=func,
            category=category,
        )

        target_registry = registry or get_global_registry()
        target_registry.register(wrapped)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        wrapper._tool = wrapped
        return wrapper

    return decorator
