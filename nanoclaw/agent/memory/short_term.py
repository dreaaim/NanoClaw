"""Short-term memory implementation"""

import uuid
from typing import Any, Dict, List, Optional

from nanoclaw.agent.memory.base import MemoryEntry, MemoryType


class ShortTermMemory:
    """Short-term memory manager for session-level context"""

    def __init__(self, limit: int = 100):
        """Initialize short-term memory"""
        self.limit = limit
        self._memories: List[MemoryEntry] = []

    def add(
        self,
        content: str,
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a short-term memory entry"""
        memory_id = str(uuid.uuid4())
        entry = MemoryEntry(
            id=memory_id,
            content=content,
            memory_type=MemoryType.SHORT_TERM,
            metadata=metadata or {},
            agent_id=agent_id,
            session_id=session_id,
        )
        self._memories.append(entry)
        if len(self._memories) > self.limit:
            self._memories.pop(0)
        return memory_id

    def get(self, limit: int = 10) -> List[MemoryEntry]:
        """Get recent short-term memories"""
        return self._memories[-limit:] if self._memories else []

    def get_all(self) -> List[MemoryEntry]:
        """Get all short-term memories"""
        return self._memories.copy()

    def search(self, query: str, limit: int = 10) -> List[MemoryEntry]:
        """Search short-term memories by keyword"""
        query_lower = query.lower()
        results = [
            m for m in reversed(self._memories)
            if query_lower in m.content.lower()
        ]
        return results[:limit]

    def clear(self) -> bool:
        """Clear all short-term memories"""
        self._memories.clear()
        return True

    def size(self) -> int:
        """Get current memory size"""
        return len(self._memories)

    def is_full(self) -> bool:
        """Check if memory is at capacity"""
        return len(self._memories) >= self.limit
