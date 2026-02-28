"""Mem0 client wrapper for memory management"""

import uuid
from typing import Any, Dict, List, Optional

from nanoclaw.agent.memory.base import MemoryEntry, MemoryStore, MemoryType
from nanoclaw.core.config import Config


class Mem0Client:
    """Mem0 client wrapper for agent memory management"""

    def __init__(self, config: Optional[Config] = None):
        """Initialize Mem0 client"""
        self.config = config or Config()
        self._client = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize mem0 client"""
        try:
            import mem0
            memory_config = {
                "provider": self.config.get("memory.provider", "chroma"),
                "collection_name": self.config.get("memory.collection_name", "nanoclaw_memory"),
            }
            api_key = self.config.get("memory.api_key")
            if api_key:
                memory_config["api_key"] = api_key
            self._client = mem0.Memory.from_config(config=memory_config)
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Mem0 client: {e}")

    def add(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.SHORT_TERM,
        user_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a memory entry"""
        memory_id = str(uuid.uuid4())
        mem_metadata = metadata or {}
        if user_id:
            mem_metadata["user_id"] = user_id
        if agent_id:
            mem_metadata["agent_id"] = agent_id
        if session_id:
            mem_metadata["session_id"] = session_id
        mem_metadata["memory_type"] = memory_type.value

        try:
            result = self._client.add(
                messages=[{"role": "user", "content": content}],
                user_id=user_id or agent_id or "default",
                metadata=mem_metadata,
            )
            if result and "id" in result:
                return result["id"]
            return memory_id
        except Exception:
            return memory_id

    def search(
        self,
        query: str,
        limit: int = 10,
        user_id: Optional[str] = None,
        memory_type: Optional[MemoryType] = None,
    ) -> List[MemoryEntry]:
        """Search memories by semantic similarity"""
        try:
            search_kwargs = {
                "query": query,
                "limit": limit,
            }
            if user_id:
                search_kwargs["user_id"] = user_id

            results = self._client.search(**search_kwargs)
            entries = []
            for item in results:
                mem_type = MemoryType.LONG_TERM
                if item.get("metadata", {}).get("memory_type") == "short_term":
                    mem_type = MemoryType.SHORT_TERM
                entry = MemoryEntry(
                    id=item.get("id", str(uuid.uuid4())),
                    content=item.get("content", ""),
                    memory_type=mem_type,
                    metadata=item.get("metadata", {}),
                    timestamp=item.get("created_at", 0) or 0,
                )
                if memory_type and entry.memory_type != memory_type:
                    continue
                entries.append(entry)
            return entries
        except Exception:
            return []

    def get_all(
        self,
        user_id: Optional[str] = None,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100,
    ) -> List[MemoryEntry]:
        """Get all memories"""
        try:
            get_kwargs = {"limit": limit}
            if user_id:
                get_kwargs["user_id"] = user_id
            results = self._client.get_all(**get_kwargs)
            entries = []
            for item in results:
                mem_type = MemoryType.LONG_TERM
                if item.get("metadata", {}).get("memory_type") == "short_term":
                    mem_type = MemoryType.SHORT_TERM
                entry = MemoryEntry(
                    id=item.get("id", str(uuid.uuid4())),
                    content=item.get("content", ""),
                    memory_type=mem_type,
                    metadata=item.get("metadata", {}),
                    timestamp=item.get("created_at", 0) or 0,
                )
                if memory_type and entry.memory_type != memory_type:
                    continue
                entries.append(entry)
            return entries
        except Exception:
            return []

    def delete(self, memory_id: str) -> bool:
        """Delete a memory entry"""
        try:
            self._client.delete(memory_id=memory_id)
            return True
        except Exception:
            return False

    def clear(self, user_id: Optional[str] = None, memory_type: Optional[MemoryType] = None) -> bool:
        """Clear memories"""
        try:
            if memory_type == MemoryType.SHORT_TERM:
                return True
            delete_kwargs = {}
            if user_id:
                delete_kwargs["user_id"] = user_id
            self._client.delete_all(**delete_kwargs)
            return True
        except Exception:
            return False


class FallbackMemoryStore(MemoryStore):
    """Fallback memory store when mem0 is not available"""

    def __init__(self):
        self._memories: Dict[str, MemoryEntry] = {}

    def add(self, entry: MemoryEntry) -> str:
        self._memories[entry.id] = entry
        return entry.id

    def get(self, memory_id: str) -> Optional[MemoryEntry]:
        return self._memories.get(memory_id)

    def search(
        self,
        query: str,
        limit: int = 10,
        memory_type: Optional[MemoryType] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[MemoryEntry]:
        results = []
        query_lower = query.lower()
        for entry in self._memories.values():
            if memory_type and entry.memory_type != memory_type:
                continue
            if query_lower in entry.content.lower():
                results.append(entry)
                if len(results) >= limit:
                    break
        return results[:limit]

    def update(self, memory_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        if memory_id in self._memories:
            self._memories[memory_id].content = content
            if metadata:
                self._memories[memory_id].metadata.update(metadata)
            return True
        return False

    def delete(self, memory_id: str) -> bool:
        if memory_id in self._memories:
            del self._memories[memory_id]
            return True
        return False

    def list(
        self,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[MemoryEntry]:
        entries = list(self._memories.values())
        if memory_type:
            entries = [e for e in entries if e.memory_type == memory_type]
        entries.sort(key=lambda x: x.timestamp, reverse=True)
        return entries[offset:offset + limit]

    def clear(self, memory_type: Optional[MemoryType] = None) -> bool:
        if memory_type:
            to_delete = [k for k, v in self._memories.items() if v.memory_type == memory_type]
            for k in to_delete:
                del self._memories[k]
        else:
            self._memories.clear()
        return True
