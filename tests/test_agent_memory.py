"""Tests for agent memory module"""

import sys
import os

test_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(test_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import pytest
from nanoclaw.agent.memory.short_term import ShortTermMemory
from nanoclaw.agent.memory.long_term import LongTermMemory
from nanoclaw.agent.memory.mem0_client import FallbackMemoryStore
from nanoclaw.agent.memory.base import MemoryType


class TestShortTermMemory:
    """Test short-term memory"""

    def test_initialization(self):
        """Test ShortTermMemory initialization"""
        stm = ShortTermMemory(limit=50)
        assert stm.limit == 50
        assert stm.size() == 0

    def test_add_memory(self):
        """Test adding memory"""
        stm = ShortTermMemory(limit=10)
        memory_id = stm.add("Test content", agent_id="agent1")
        assert memory_id is not None
        assert stm.size() == 1

    def test_memory_limit(self):
        """Test memory limit enforcement"""
        stm = ShortTermMemory(limit=3)
        for i in range(5):
            stm.add(f"Content {i}")
        assert stm.size() == 3

    def test_get_memories(self):
        """Test getting memories"""
        stm = ShortTermMemory(limit=10)
        stm.add("First")
        stm.add("Second")
        results = stm.get(limit=10)
        assert len(results) == 2

    def test_search(self):
        """Test memory search"""
        stm = ShortTermMemory(limit=10)
        stm.add("Python programming")
        stm.add("JavaScript web")
        results = stm.search("Python")
        assert len(results) >= 1

    def test_clear(self):
        """Test clearing memories"""
        stm = ShortTermMemory(limit=10)
        stm.add("Test")
        stm.clear()
        assert stm.size() == 0


class TestLongTermMemory:
    """Test long-term memory"""

    def test_initialization(self):
        """Test LongTermMemory initialization"""
        ltm = LongTermMemory(use_fallback=True)
        assert ltm is not None

    def test_add_memory(self):
        """Test adding long-term memory"""
        ltm = LongTermMemory(use_fallback=True)
        memory_id = ltm.add("Important fact", agent_id="agent1")
        assert memory_id is not None

    def test_search(self):
        """Test long-term memory search"""
        ltm = LongTermMemory(use_fallback=True)
        ltm.add("Python is a great language", agent_id="agent1")
        results = ltm.search("Python")
        assert len(results) >= 1

    def test_clear(self):
        """Test clearing long-term memory"""
        ltm = LongTermMemory(use_fallback=True)
        ltm.add("Test")
        ltm.clear()
        results = ltm.get_all()
        assert len(results) == 0


class TestFallbackMemoryStore:
    """Test fallback memory store"""

    def test_add_and_get(self):
        """Test add and get operations"""
        store = FallbackMemoryStore()
        from nanoclaw.agent.memory.base import MemoryEntry
        entry = MemoryEntry(
            id="test1",
            content="Test content",
            memory_type=MemoryType.SHORT_TERM
        )
        store.add(entry)
        result = store.get("test1")
        assert result is not None
        assert result.content == "Test content"

    def test_search(self):
        """Test search operation"""
        store = FallbackMemoryStore()
        from nanoclaw.agent.memory.base import MemoryEntry
        entry = MemoryEntry(
            id="test1",
            content="Python programming",
            memory_type=MemoryType.SHORT_TERM
        )
        store.add(entry)
        results = store.search("Python", limit=10)
        assert len(results) >= 1

    def test_delete(self):
        """Test delete operation"""
        store = FallbackMemoryStore()
        from nanoclaw.agent.memory.base import MemoryEntry
        entry = MemoryEntry(
            id="test1",
            content="Test",
            memory_type=MemoryType.SHORT_TERM
        )
        store.add(entry)
        store.delete("test1")
        assert store.get("test1") is None


class TestBackwardCompatibility:
    """Test backward compatibility with existing API"""

    def test_agent_memory_interface(self):
        """Test AgentMemory interface compatibility"""
        from nanoclaw.agent.memory import memory

        AgentMemory = memory.AgentMemory
        memory_instance = AgentMemory(use_fallback=True)

        memory_instance.add_short_term_memory({"content": "test", "timestamp": 123456})
        result = memory_instance.get_short_term_memory(limit=10)
        assert len(result) > 0

        memory_instance.add_long_term_memory("key", "value")
        result = memory_instance.get_long_term_memory("key")
        assert result is not None

        memory_instance.search_memory("test")
        memory_instance.clear_short_term_memory()
        memory_instance.clear_long_term_memory()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
