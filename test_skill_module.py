"""Test script for skill module"""

import sys
sys.path.insert(0, '.')

from pathlib import Path, PurePath

print("=== Testing Skill Module ===\n")

print("1. Testing SkillMetadata...")
from nanoclaw.skill.base import SkillMetadata
metadata = SkillMetadata(
    category="testing",
    tags=["demo", "test"],
    author="Test Author",
    version="1.0.0"
)
print(f"   - Category: {metadata.category}")
print(f"   - Tags: {metadata.tags}")
print(f"   - Version: {metadata.version}")
print("   ✓ SkillMetadata works!\n")

print("2. Testing Skill base class...")
from nanoclaw.skill.base import Skill, FileSkill

class TestSkill(Skill):
    def load(self):
        self._loaded = True
        self._content = "Test content"
    
    def get_prompt(self):
        return self._content or ""

skill = TestSkill("test-skill", "A test skill", metadata)
print(f"   - Name: {skill.name}")
print(f"   - Description: {skill.description}")
skill.load()
print(f"   - Loaded: {skill.is_loaded}")
print(f"   - Prompt: {skill.get_prompt()}")
print("   ✓ Skill base class works!\n")

print("3. Testing SkillParser...")
from nanoclaw.skill.parser import SkillParser, SkillDefinition
parser = SkillParser()

test_md = """---
name: test-skill
description: A test skill for demonstration
license: MIT
compatibility: ">=1.0"
metadata:
  category: testing
  tags: [test, demo, example]
  version: "1.0"
  author: Test Author
  examples:
    - Example 1
    - Example 2
allowed-tools:
  - tool1
  - tool2
---

# Test Skill Content

This is the main content of the skill.

## Features

- Feature 1
- Feature 2
"""

definition = parser.parse_content(test_md)
print(f"   - Name: {definition.name}")
print(f"   - Description: {definition.description}")
print(f"   - License: {definition.license}")
print(f"   - Compatibility: {definition.compatibility}")
print(f"   - Category: {definition.metadata.category}")
print(f"   - Tags: {definition.metadata.tags}")
print(f"   - Version: {definition.metadata.version}")
print(f"   - Allowed tools: {definition.allowed_tools}")
print(f"   - Content preview: {definition.content[:50]}...")

prompt = parser.extract_prompt(definition)
print(f"   - Prompt length: {len(prompt)} chars")
print("   ✓ SkillParser works!\n")

print("4. Testing SkillLoader...")
from nanoclaw.skill.loader import SkillLoader, SkillInfo, ValidationError

temp_dir = Path("test_skills")
temp_dir.mkdir(exist_ok=True)
skill_dir = temp_dir / "my-skill"
skill_dir.mkdir(exist_ok=True)

skill_file = skill_dir / "SKILL.md"
skill_file.write_text(test_md, encoding="utf-8")

loader = SkillLoader(temp_dir)
skills = loader.scan_directory()
print(f"   - Scanned {len(skills)} skill(s)")
for info in skills:
    print(f"   - Skill: {info.definition.name}")
    print(f"   - Description: {info.definition.description}")
    print(f"   - Path: {info.root_path}")

loaded_info = loader.get_skill("test-skill")
print(f"   - Retrieved skill: {loaded_info.skill.name if loaded_info else 'None'}")

import shutil
shutil.rmtree(temp_dir)
print("   ✓ SkillLoader works!\n")

print("5. Testing FileAgentSkillsProvider (three-phase disclosure)...")
from nanoclaw.skill.provider import FileAgentSkillsProvider, DisclosurePhase, ToolDefinition

provider = FileAgentSkillsProvider(Path("test_skills"))
print(f"   - Disclosure phases: {[p.value for p in DisclosurePhase]}")
print(f"   - Tools available:")
for tool in provider.get_tools():
    print(f"     * {tool.name}: {tool.description}")

tools_json = provider.get_tools_json()
print(f"   - Tools JSON length: {len(tools_json)} chars")
print("   ✓ FileAgentSkillsProvider works!\n")

print("6. Testing SkillRegistry...")
from nanoclaw.skill.registry import SkillRegistry

registry = SkillRegistry()
registry.register_skill("test-skill", {"name": "Test Skill", "version": "1.0"})
retrieved = registry.get_skill("test-skill")
print(f"   - Registered: {retrieved['name']}")
print(f"   - List: {registry.list_skills()}")
print(f"   - Search: {registry.search_skills('test')}")
print("   ✓ SkillRegistry works!\n")

print("7. Testing SkillExecutor...")
from nanoclaw.skill.executor import SkillExecutor

executor = SkillExecutor()
result = executor.execute_skill("test", {"param": "value"})
print(f"   - Execution result: {result['status']}")
print(f"   - Schema: {executor.get_skill_schema('test')}")
print("   ✓ SkillExecutor works!\n")

print("=== All Tests Passed! ===")
