"""File-based skills provider following Microsoft Agent Framework pattern"""

import json
import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import SkillMetadata
from .loader import SkillInfo, SkillLoader
from .parser import SkillParser


logger = logging.getLogger(__name__)


class DisclosurePhase(Enum):
    """Three-phase progressive disclosure phases"""
    PROMPT = "prompt"
    LOAD = "load"
    READ = "read"


@dataclass
class ToolDefinition:
    """Tool definition for skills provider"""
    name: str
    description: str
    parameters: Dict[str, Any]


class FileAgentSkillsProvider:
    """File-based skills provider following Microsoft Agent Framework pattern

    Implements three-phase progressive disclosure:
    - PROMPT: Returns skill summary for initial prompt
    - LOAD: Loads skill content for detailed interaction
    - READ: Reads specific skill resources (scripts, references, assets)
    """

    def __init__(
        self,
        skills_root: Optional[Path] = None,
        max_depth: int = 2
    ):
        self._skills_root = skills_root
        self._loader = SkillLoader(skills_root)
        self._parser = SkillParser()
        self._loaded_skills: Dict[str, SkillInfo] = {}
        self._disclosure_cache: Dict[str, DisclosurePhase] = {}

    @property
    def skills_root(self) -> Optional[Path]:
        return self._skills_root

    def initialize(self) -> List[str]:
        """Initialize the provider and scan for skills"""
        if not self._skills_root:
            return []

        self._loaded_skills.clear()
        skill_infos = self._loader.scan_directory()

        for info in skill_infos:
            self._loaded_skills[info.definition.name] = info
            self._disclosure_cache[info.definition.name] = DisclosurePhase.PROMPT

        return [info.definition.name for info in skill_infos]

    def load_skill(self, skill_name: str) -> Dict[str, Any]:
        """Load skill (Phase 2: Load)

        Loads skill content and updates disclosure phase to LOAD.
        """
        if skill_name not in self._loaded_skills:
            skill_infos = self._loader.scan_directory()
            for info in skill_infos:
                self._loaded_skills[info.definition.name] = info

        info = self._loaded_skills.get(skill_name)
        if not info:
            return {
                "success": False,
                "error": f"Skill '{skill_name}' not found"
            }

        try:
            info.skill.load()
            self._disclosure_cache[skill_name] = DisclosurePhase.LOAD

            return {
                "success": True,
                "skill_name": skill_name,
                "description": info.definition.description,
                "allowed_tools": info.definition.allowed_tools,
                "metadata": {
                    "category": info.definition.metadata.category,
                    "tags": info.definition.metadata.tags,
                    "version": info.definition.metadata.version
                },
                "phase": DisclosurePhase.LOAD.value
            }
        except Exception as e:
            logger.error(f"Failed to load skill '{skill_name}': {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def read_skill_resource(
        self,
        skill_name: str,
        resource_path: str
    ) -> Dict[str, Any]:
        """Read skill resource (Phase 3: Read)

        Reads specific skill resources like scripts, references, or assets.
        """
        if skill_name not in self._loaded_skills:
            return {
                "success": False,
                "error": f"Skill '{skill_name}' not loaded. Call load_skill first."
            }

        info = self._loaded_skills[skill_name]
        self._disclosure_cache[skill_name] = DisclosurePhase.READ

        resource_file = info.root_path / resource_path

        if not resource_file.exists():
            return {
                "success": False,
                "error": f"Resource not found: {resource_path}"
            }

        try:
            if resource_file.is_file():
                content = resource_file.read_text(encoding="utf-8")
                return {
                    "success": True,
                    "skill_name": skill_name,
                    "resource_path": resource_path,
                    "content": content,
                    "type": "file",
                    "phase": DisclosurePhase.READ.value
                }
            elif resource_file.is_dir():
                files = [str(p.relative_to(info.root_path))
                         for p in resource_file.rglob("*") if p.is_file()]
                return {
                    "success": True,
                    "skill_name": skill_name,
                    "resource_path": resource_path,
                    "files": files,
                    "type": "directory",
                    "phase": DisclosurePhase.READ.value
                }
        except Exception as e:
            logger.error(f"Failed to read resource '{resource_path}' from skill '{skill_name}': {e}")
            return {
                "success": False,
                "error": str(e)
            }

        return {
            "success": False,
            "error": "Unknown resource type"
        }

    def get_skill_prompt(self, skill_name: str) -> str:
        """Get skill prompt (Phase 1: Prompt)

        Returns skill summary for initial prompt.
        """
        if skill_name not in self._loaded_skills:
            return ""

        info = self._loaded_skills[skill_name]
        return self._parser.extract_prompt(info.definition)

    def get_skill_summary(self, skill_name: str) -> Dict[str, Any]:
        """Get skill summary"""
        if skill_name not in self._loaded_skills:
            return {}

        info = self._loaded_skills[skill_name]
        return {
            "name": info.definition.name,
            "description": info.definition.description,
            "license": info.definition.license,
            "compatibility": info.definition.compatibility,
            "metadata": {
                "category": info.definition.metadata.category,
                "tags": info.definition.metadata.tags,
                "author": info.definition.metadata.author,
                "version": info.definition.metadata.version
            },
            "allowed_tools": info.definition.allowed_tools,
            "disclosure_phase": self._disclosure_cache.get(skill_name, DisclosurePhase.PROMPT).value
        }

    def list_skills(self) -> List[str]:
        """List all available skill names"""
        return list(self._loaded_skills.keys())

    def get_all_skill_summaries(self) -> List[Dict[str, Any]]:
        """Get summaries of all skills"""
        return [self.get_skill_summary(name) for name in self._loaded_skills.keys()]

    def get_tools(self) -> List[ToolDefinition]:
        """Get tool definitions for the skills provider"""
        return [
            ToolDefinition(
                name="load_skill",
                description="Load a skill to enable full interaction with it. This is Phase 2 of the progressive disclosure.",
                parameters={
                    "type": "object",
                    "properties": {
                        "skill_name": {
                            "type": "string",
                            "description": "The name of the skill to load"
                        }
                    },
                    "required": ["skill_name"]
                }
            ),
            ToolDefinition(
                name="read_skill_resource",
                description="Read a specific resource file from a loaded skill. This is Phase 3 of the progressive disclosure.",
                parameters={
                    "type": "object",
                    "properties": {
                        "skill_name": {
                            "type": "string",
                            "description": "The name of the skill"
                        },
                        "resource_path": {
                            "type": "string",
                            "description": "Relative path to the resource (e.g., 'scripts/script.py', 'references/doc.md')"
                        }
                    },
                    "required": ["skill_name", "resource_path"]
                }
            )
        ]

    def get_tools_json(self) -> str:
        """Get tools definition as JSON string"""
        tools = []
        for tool in self.get_tools():
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters
            })
        return json.dumps(tools, indent=2)

    def find_skills_by_tag(self, tag: str) -> List[SkillInfo]:
        """Find skills by tag"""
        return self._loader.find_skill_by_tag(tag)

    def find_skills_by_category(self, category: str) -> List[SkillInfo]:
        """Find skills by category"""
        return self._loader.find_skill_by_category(category)

    def get_skill_directory_structure(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """Get skill directory structure"""
        if skill_name not in self._loaded_skills:
            return None

        info = self._loaded_skills[skill_name]
        root = info.root_path

        def build_tree(path: Path) -> Dict[str, Any]:
            if path.is_file():
                return {"type": "file", "name": path.name}
            children = {}
            for item in sorted(path.iterdir()):
                if not item.name.startswith(".") and item.name != "__pycache__":
                    children[item.name] = build_tree(item)
            return {"type": "directory", "name": path.name, "children": children}

        structure = build_tree(root.relative_to(root.parent))
        return structure
