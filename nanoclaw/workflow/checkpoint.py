from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class Checkpoint:
    id: str
    workflow_id: str
    execution_id: str
    node_states: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Checkpoint):
            return False
        return self.id == other.id


class CheckpointManager:
    def __init__(self):
        self._checkpoints: Dict[str, Checkpoint] = {}
        self._execution_checkpoints: Dict[str, List[str]] = {}

    def save(
        self,
        checkpoint_id: str,
        workflow_id: str,
        execution_id: str,
        node_states: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Checkpoint:
        checkpoint = Checkpoint(
            id=checkpoint_id,
            workflow_id=workflow_id,
            execution_id=execution_id,
            node_states=node_states,
            context=context,
            created_at=datetime.now(),
        )
        self._checkpoints[checkpoint_id] = checkpoint
        if execution_id not in self._execution_checkpoints:
            self._execution_checkpoints[execution_id] = []
        self._execution_checkpoints[execution_id].append(checkpoint_id)
        return checkpoint

    def restore(self, checkpoint_id: str) -> Optional[Checkpoint]:
        return self._checkpoints.get(checkpoint_id)

    def list(self, workflow_id: Optional[str] = None, execution_id: Optional[str] = None) -> List[Checkpoint]:
        checkpoints = list(self._checkpoints.values())
        if workflow_id:
            checkpoints = [cp for cp in checkpoints if cp.workflow_id == workflow_id]
        if execution_id:
            checkpoints = [cp for cp in checkpoints if cp.execution_id == execution_id]
        return sorted(checkpoints, key=lambda cp: cp.created_at)

    def delete(self, checkpoint_id: str) -> bool:
        if checkpoint_id in self._checkpoints:
            checkpoint = self._checkpoints[checkpoint_id]
            execution_id = checkpoint.execution_id
            del self._checkpoints[checkpoint_id]
            if execution_id in self._execution_checkpoints:
                try:
                    self._execution_checkpoints[execution_id].remove(checkpoint_id)
                except ValueError:
                    pass
            return True
        return False

    def get_latest(self, execution_id: str) -> Optional[Checkpoint]:
        checkpoints = self.list(execution_id=execution_id)
        if checkpoints:
            return checkpoints[-1]
        return None

    def clear(self, execution_id: Optional[str] = None) -> int:
        count = 0
        if execution_id:
            checkpoint_ids = self._execution_checkpoints.get(execution_id, [])
            for checkpoint_id in checkpoint_ids:
                if checkpoint_id in self._checkpoints:
                    del self._checkpoints[checkpoint_id]
                    count += 1
            if execution_id in self._execution_checkpoints:
                del self._execution_checkpoints[execution_id]
        else:
            count = len(self._checkpoints)
            self._checkpoints.clear()
            self._execution_checkpoints.clear()
        return count
