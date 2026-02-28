"""Skill module - Core classes for skill management"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class SkillMetadata:
    """Skill metadata class"""
    category: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    author: Optional[str] = None
    version: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    examples: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


class Skill(ABC):
    """Base class for all skills"""

    def __init__(
        self,
        name: str,
        description: str,
        metadata: Optional[SkillMetadata] = None,
    ):
        self._name = name
        self._description = description
        self._metadata = metadata or SkillMetadata()
        self._loaded = False
        self._content: Optional[str] = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def metadata(self) -> SkillMetadata:
        return self._metadata

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @abstractmethod
    def load(self) -> None:
        """Load skill content"""
        pass

    @abstractmethod
    def get_prompt(self) -> str:
        """Get skill prompt for agent"""
        pass

    def unload(self) -> None:
        """Unload skill content"""
        self._loaded = False
        self._content = None


class FileSkill(Skill):
    """File-based skill implementation"""

    def __init__(
        self,
        name: str,
        description: str,
        file_path: Path,
        metadata: Optional[SkillMetadata] = None,
    ):
        super().__init__(name, description, metadata)
        self._file_path = file_path
        self._raw_content: Optional[str] = None

    @property
    def file_path(self) -> Path:
        return self._file_path

    def load(self) -> None:
        """Load skill content from file"""
        if self._file_path.exists():
            self._raw_content = self._file_path.read_text(encoding="utf-8")
            self._loaded = True
        else:
            raise FileNotFoundError(f"Skill file not found: {self._file_path}")

    def get_prompt(self) -> str:
        """Get skill prompt from loaded content"""
        if not self._loaded:
            self.load()
        return self._content or ""

    def get_raw_content(self) -> str:
        """Get raw content without processing"""
        if not self._loaded:
            self.load()
        return self._raw_content or ""
