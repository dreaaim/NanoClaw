from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class NodeType(Enum):
    AGENT = "agent"
    LOGIC = "logic"
    CONDITION = "condition"
    PARALLEL = "parallel"


class WorkflowStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Node:
    id: str
    type: NodeType
    name: str
    config: Dict[str, Any] = field(default_factory=dict)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Node):
            return False
        return self.id == other.id


@dataclass
class Edge:
    id: str
    source: str
    target: str
    condition: Optional[str] = None

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Edge):
            return False
        return self.id == other.id


@dataclass
class WorkflowDefinition:
    id: str
    name: str
    description: str = ""
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    entry_point: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_node(self, node_id: str) -> Optional[Node]:
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def get_edges_from_node(self, source_id: str) -> List[Edge]:
        return [edge for edge in self.edges if edge.source == source_id]

    def get_edges_to_node(self, target_id: str) -> List[Edge]:
        return [edge for edge in self.edges if edge.target == target_id]

    def validate(self) -> bool:
        if not self.id or not self.name:
            return False
        if not self.nodes:
            return False
        node_ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                return False
        return True


@dataclass
class WorkflowExecution:
    id: str
    workflow_id: str
    status: WorkflowStatus
    current_node: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, WorkflowExecution):
            return False
        return self.id == other.id
