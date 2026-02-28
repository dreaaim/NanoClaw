"""Base tool interface"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List


class BaseTool(ABC):
    """Abstract base class for all tools"""

    def __init__(self, name: str, description: str, category: Optional[str] = None):
        self._name = name
        self._description = description
        self._category = category

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def category(self) -> Optional[str]:
        return self._category

    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters"""
        pass

    @abstractmethod
    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        pass

    def validate_params(self, params: Dict[str, Any]) -> bool:
        """Validate input parameters against schema"""
        schema = self.get_schema()
        required_params = schema.get("parameters", {}).get("required", [])
        return all(param in params for param in required_params)
