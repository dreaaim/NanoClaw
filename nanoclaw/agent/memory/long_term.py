"""Long-term memory implementation"""

import uuid
from typing import Any, Dict, List, Optional

from nanoclaw.agent.memory.base import MemoryEntry, MemoryType
from nanoclaw.agent.memory.mem0_client import Mem0Client, FallbackMemoryStore


class LongTermMemory:
    """Long-term memory manager with persistent storage"""

    def __init__(
        self,
        mem0_client: Optional[Mem0Client] = None,
        use_fallback: bool = False,
    ):
        """Initialize long-term memory"""
        if use_fallback:
            self._store = FallbackMemoryStore()
        else:
            try:
                self._store = Mem0Client()
            except Exception:
                self._store = FallbackMemoryStore()

    def add(
        self,
        content: str,
        user_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a long-term memory entry"""
        memory_id = str(uuid.uuid4())
        entry = MemoryEntry(
            id=memory_id,
            content=content,
            memory_type=MemoryType.LONG_TERM,
            metadata=metadata or {},
            user_id=user_id,
            agent_id=agent_id,
        )
        if isinstance(self._store, Mem0Client):
            return self._store.add(
                content=content,
                memory_type=MemoryType.LONG_TERM,
                user_id=user_id,
                agent_id=agent_id,
                metadata=metadata,
            )
        else:
            return self._store.add(entry)

    def get(self, memory_id: str) -> Optional[MemoryEntry]:
        """Get a long-term memory by ID"""
        return self._store.get(memory_id)

    def search(
        self,
        query: str,
        limit: int = 10,
        user_id: Optional[str] = None,
    ) -> List[MemoryEntry]:
        """Search long-term memories by semantic similarity"""
        if isinstance(self._store, Mem0Client):
            return self._store.search(
                query=query,
                limit=limit,
                user_id=user_id,
                memory_type=MemoryType.LONG_TERM,
            )
        else:
            return self._store.search(
                query=query,
                limit=limit,
                memory_type=MemoryType.LONG_TERM,
            )

    def get_all(
        self,
        user_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[MemoryEntry]:
        """Get all long-term memories"""
        if isinstance(self._store, Mem0Client):
            return self._store.get_all(
                user_id=user_id,
                memory_type=MemoryType.LONG_TERM,
                limit=limit,
            )
        else:
            return self._store.list(
                memory_type=MemoryType.LONG_TERM,
                limit=limit,
            )

    def update(
        self,
        memory_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Update a long-term memory entry"""
        return self._store.update(memory_id, content, metadata)

    def delete(self, memory_id: str) -> bool:
        """Delete a long-term memory entry"""
        return self._store.delete(memory_id)

    def clear(self, user_id: Optional[str] = None) -> bool:
        """Clear long-term memories"""
        if isinstance(self._store, Mem0Client):
            return self._store.clear(user_id=user_id, memory_type=MemoryType.LONG_TERM)
        else:
            return self._store.clear(memory_type=MemoryType.LONG_TERM)
