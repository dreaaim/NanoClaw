"""Skill loader for loading and managing skills from filesystem"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .base import FileSkill, Skill, SkillMetadata
from .parser import SkillDefinition, SkillParser


@dataclass
class SkillInfo:
    """Skill information container"""
    skill: Skill
    definition: SkillDefinition
    root_path: Path


logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Skill validation error"""
    pass


class SkillLoader:
    """Skill loader class for loading skills from filesystem"""

    SKILL_FILE = "SKILL.md"
    MAX_DEPTH = 2

    def __init__(self, skills_root: Optional[Path] = None):
        self._skills_root = skills_root
        self._skills: Dict[str, SkillInfo] = {}
        self._parser = SkillParser()

    @property
    def skills_root(self) -> Optional[Path]:
        return self._skills_root

    @skills_root.setter
    def skills_root(self, value: Path) -> None:
        self._skills_root = value
        self._skills.clear()

    def load_skill(self, skill_path: Path) -> SkillInfo:
        """Load a single skill from path"""
        skill_file = skill_path / self.SKILL_FILE

        if not skill_file.exists():
            raise FileNotFoundError(f"SKILL.md not found in: {skill_path}")

        definition = self._parser.parse(skill_file)
        self._validate_definition(definition, skill_path)

        metadata = SkillMetadata(
            category=definition.metadata.category,
            tags=definition.metadata.tags,
            author=definition.metadata.author,
            version=definition.metadata.version,
            created_at=definition.metadata.created_at,
            updated_at=definition.metadata.updated_at,
            examples=definition.metadata.examples,
            extra=definition.metadata.extra
        )

        skill = FileSkill(
            name=definition.name,
            description=definition.description,
            file_path=skill_file,
            metadata=metadata
        )
        skill._content = self._parser.extract_prompt(definition)

        return SkillInfo(skill=skill, definition=definition, root_path=skill_path)

    def _validate_definition(self, definition: SkillDefinition, path: Path) -> None:
        """Validate skill definition"""
        if not definition.name or definition.name == "unknown":
            raise ValidationError(f"Invalid skill name in: {path}")

        if not definition.description:
            logger.warning(f"Skill '{definition.name}' has no description")

    def scan_directory(self, root: Optional[Path] = None) -> List[SkillInfo]:
        """Scan skills directory and load all valid skills"""
        skills_root = root or self._skills_root

        if not skills_root:
            raise ValueError("Skills root directory not set")

        if not skills_root.exists():
            raise FileNotFoundError(f"Skills directory not found: {skills_root}")

        self._skills.clear()
        skill_infos = self._scan_recursive(skills_root, depth=0)

        for info in skill_infos:
            self._skills[info.definition.name] = info

        return skill_infos

    def _scan_recursive(self, directory: Path, depth: int) -> List[SkillInfo]:
        """Recursively scan directory for skills"""
        skill_infos: List[SkillInfo] = []

        if depth > self.MAX_DEPTH:
            return skill_infos

        skill_file = directory / self.SKILL_FILE
        if skill_file.exists():
            try:
                info = self.load_skill(directory)
                skill_infos.append(info)
                logger.info(f"Loaded skill: {info.definition.name}")
            except Exception as e:
                logger.error(f"Failed to load skill from {directory}: {e}")

        for item in directory.iterdir():
            if item.is_dir() and not item.name.startswith("."):
                if item.name not in ("scripts", "references", "assets", "__pycache__"):
                    skill_infos.extend(self._scan_recursive(item, depth + 1))

        return skill_infos

    def get_skill(self, name: str) -> Optional[SkillInfo]:
        """Get skill by name"""
        return self._skills.get(name)

    def list_skills(self) -> List[str]:
        """List all loaded skill names"""
        return list(self._skills.keys())

    def get_all_skill_definitions(self) -> List[SkillDefinition]:
        """Get all skill definitions"""
        return [info.definition for info in self._skills.values()]

    def find_skill_by_tag(self, tag: str) -> List[SkillInfo]:
        """Find skills by tag"""
        results = []
        for info in self._skills.values():
            if tag in info.definition.metadata.tags:
                results.append(info)
        return results

    def find_skill_by_category(self, category: str) -> List[SkillInfo]:
        """Find skills by category"""
        results = []
        for info in self._skills.values():
            if info.definition.metadata.category == category:
                results.append(info)
        return results
