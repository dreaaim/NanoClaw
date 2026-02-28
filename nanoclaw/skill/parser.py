"""SKILL.md parser for parsing skill definition files"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from .base import SkillMetadata


@dataclass
class SkillDefinition:
    """Skill definition parsed from SKILL.md"""
    name: str
    description: str
    license: Optional[str] = None
    compatibility: Optional[str] = None
    metadata: SkillMetadata = field(default_factory=SkillMetadata)
    allowed_tools: List[str] = field(default_factory=list)
    content: str = ""
    raw_yaml: str = ""


class SkillParser:
    """Parser for SKILL.md files"""

    FRONTMATTER_PATTERN = re.compile(
        r"^---\s*\n(.*?)\n---\s*\n(.*)$",
        re.DOTALL
    )

    def parse(self, file_path: Path) -> SkillDefinition:
        """Parse a SKILL.md file"""
        if not file_path.exists():
            raise FileNotFoundError(f"Skill file not found: {file_path}")

        content = file_path.read_text(encoding="utf-8")
        return self.parse_content(content)

    def parse_content(self, content: str) -> SkillDefinition:
        """Parse SKILL.md content"""
        match = self.FRONTMATTER_PATTERN.match(content)

        if not match:
            return SkillDefinition(
                name="unknown",
                description="",
                content=content.strip()
            )

        yaml_part = match.group(1).strip()
        markdown_part = match.group(2).strip()

        yaml_data = self._parse_yaml(yaml_part)

        name = yaml_data.get("name", "unknown")
        description = yaml_data.get("description", "")

        metadata_dict = yaml_data.get("metadata", {})
        metadata = self._build_metadata(metadata_dict)

        allowed_tools = yaml_data.get("allowed-tools", [])

        return SkillDefinition(
            name=name,
            description=description,
            license=yaml_data.get("license"),
            compatibility=yaml_data.get("compatibility"),
            metadata=metadata,
            allowed_tools=allowed_tools,
            content=markdown_part,
            raw_yaml=yaml_part
        )

    def _parse_yaml(self, yaml_str: str) -> Dict[str, Any]:
        """Parse YAML frontmatter"""
        try:
            return yaml.safe_load(yaml_str) or {}
        except yaml.YAMLError as e:
            return {}

    def _build_metadata(self, metadata_dict: Dict[str, Any]) -> SkillMetadata:
        """Build SkillMetadata from dictionary"""
        return SkillMetadata(
            category=metadata_dict.get("category"),
            tags=metadata_dict.get("tags", []),
            author=metadata_dict.get("author"),
            version=metadata_dict.get("version"),
            created_at=metadata_dict.get("created_at"),
            updated_at=metadata_dict.get("updated_at"),
            examples=metadata_dict.get("examples", []),
            extra={k: v for k, v in metadata_dict.items()
                   if k not in ("category", "tags", "author", "version",
                                "created_at", "updated_at", "examples")}
        )

    def extract_prompt(self, definition: SkillDefinition) -> str:
        """Extract prompt from skill definition"""
        return self._build_prompt(definition)

    def _build_prompt(self, definition: SkillDefinition) -> str:
        """Build prompt from skill definition"""
        parts = []

        parts.append(f"# Skill: {definition.name}")
        parts.append(f"\n{definition.description}")

        if definition.metadata.examples:
            parts.append("\n## Examples")
            for example in definition.metadata.examples:
                parts.append(f"- {example}")

        if definition.allowed_tools:
            parts.append(f"\n## Allowed Tools: {', '.join(definition.allowed_tools)}")

        parts.append("\n## Content\n" + definition.content)

        return "\n".join(parts)
