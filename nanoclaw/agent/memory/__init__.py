"""Memory module for agent memory management"""

from typing import Any, Dict, List, Optional
import time

from nanoclaw.agent.memory.base import MemoryStore, MemoryEntry, MemoryType
from nanoclaw.agent.memory.short_term import ShortTermMemory
from nanoclaw.agent.memory.long_term import LongTermMemory
from nanoclaw.agent.memory.mem0_client import Mem0Client, FallbackMemoryStore
from nanoclaw.core.config import Config

class AgentMemory:
    """Agent memory class with mem0 integration"""

    def __init__(
        self,
        config: Optional[Config] = None,
        short_term_limit: int = 100,
        use_fallback: bool = False,
    ):
        """Initialize AgentMemory with mem0 backend"""
        self.config = config or Config()
        self.short_term_limit = short_term_limit or self.config.get(
            "memory.short_term_limit", 100
        )

        self._short_term = ShortTermMemory(limit=self.short_term_limit)

        if use_fallback:
            self._long_term = LongTermMemory(use_fallback=True)
        else:
            try:
                mem0_client = Mem0Client(self.config)
                self._long_term = LongTermMemory(mem0_client=mem0_client)
            except Exception:
                self._long_term = LongTermMemory(use_fallback=True)

    def add_short_term_memory(self, memory: Dict[str, Any]) -> str:
        """Add short term memory"""
        content = memory.get("content", str(memory))
        agent_id = memory.get("agent_id")
        session_id = memory.get("session_id")
        metadata = {k: v for k, v in memory.items() if k not in ("content", "agent_id", "session_id")}

        return self._short_term.add(
            content=content,
            agent_id=agent_id,
            session_id=session_id,
            metadata=metadata,
        )

    def get_short_term_memory(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get short term memory"""
        entries = self._short_term.get(limit=limit)
        return [entry.to_dict() for entry in entries]

    def add_long_term_memory(self, key: str, value: Any) -> str:
        """Add long term memory"""
        content = f"{key}: {value}" if not isinstance(value, str) else f"{key} - {value}"
        return self._long_term.add(
            content=content,
            metadata={"key": key},
        )

    def get_long_term_memory(self, key: str) -> Optional[Any]:
        """Get long term memory by key"""
        memories = self._long_term.get_all(limit=1000)
        for memory in memories:
            if memory.metadata.get("key") == key:
                return memory.content
        return None

    def search_memory(
        self,
        query: str,
        limit: int = 10,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search memory across short-term and long-term"""
        results = []

        if memory_type is None or memory_type == "short_term":
            short_results = self._short_term.search(query=query, limit=limit)
            for entry in short_results:
                results.append({
                    **entry.to_dict(),
                    "type": "short_term",
                })

        if memory_type is None or memory_type == "long_term":
            long_results = self._long_term.search(query=query, limit=limit)
            for entry in long_results:
                results.append({
                    **entry.to_dict(),
                    "type": "long_term",
                })

        return results[:limit]

    def clear_short_term_memory(self) -> bool:
        """Clear short term memory"""
        return self._short_term.clear()

    def clear_long_term_memory(self, user_id: Optional[str] = None) -> bool:
        """Clear long term memory"""
        return self._long_term.clear(user_id=user_id)

    def clear_all_memory(self) -> bool:
        """Clear all memory"""
        self._short_term.clear()
        self._long_term.clear()
        return True

    def get_all_short_term(self) -> List[Dict[str, Any]]:
        """Get all short-term memories"""
        entries = self._short_term.get_all()
        return [entry.to_dict() for entry in entries]

    def get_all_long_term(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all long-term memories"""
        entries = self._long_term.get_all(user_id=user_id)
        return [entry.to_dict() for entry in entries]

    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        return {
            "short_term_count": self._short_term.size(),
            "short_term_limit": self.short_term_limit,
            "short_term_full": self._short_term.is_full(),
        }

__all__ = [
    "MemoryStore",
    "MemoryEntry",
    "MemoryType",
    "ShortTermMemory",
    "LongTermMemory",
    "Mem0Client",
    "FallbackMemoryStore",
    "AgentMemory",
]
