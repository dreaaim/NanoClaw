"""Base memory interface definitions"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class MemoryType(Enum):
    """Memory type enumeration"""
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"


@dataclass
class MemoryEntry:
    """Memory entry data structure"""
    id: str
    content: str
    memory_type: MemoryType
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    embedding: Optional[List[float]] = None
    user_id: Optional[str] = None
    agent_id: Optional[str] = None
    session_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "user_id": self.user_id,
            "agent_id": self.agent_id,
            "session_id": self.session_id,
        }


class MemoryStore:
    """Abstract memory store interface"""

    def add(self, entry: MemoryEntry) -> str:
        """Add a memory entry"""
        raise NotImplementedError

    def get(self, memory_id: str) -> Optional[MemoryEntry]:
        """Get a memory entry by ID"""
        raise NotImplementedError

    def search(
        self,
        query: str,
        limit: int = 10,
        memory_type: Optional[MemoryType] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[MemoryEntry]:
        """Search memories by semantic similarity"""
        raise NotImplementedError

    def update(self, memory_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update a memory entry"""
        raise NotImplementedError

    def delete(self, memory_id: str) -> bool:
        """Delete a memory entry"""
        raise NotImplementedError

    def list(
        self,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[MemoryEntry]:
        """List memory entries"""
        raise NotImplementedError

    def clear(self, memory_type: Optional[MemoryType] = None) -> bool:
        """Clear memory entries"""
        raise NotImplementedError
