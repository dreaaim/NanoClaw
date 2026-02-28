from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional


@dataclass
class WorkflowEvent:
    event_type: str
    workflow_id: str
    execution_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LifecycleEvent(WorkflowEvent):
    def __init__(
        self,
        event_type: str,
        workflow_id: str,
        execution_id: str,
        timestamp: Optional[datetime] = None,
        data: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            event_type=event_type,
            workflow_id=workflow_id,
            execution_id=execution_id,
            timestamp=timestamp or datetime.now(),
            data=data or {},
        )


class WorkflowStartedEvent(LifecycleEvent):
    def __init__(self, workflow_id: str, execution_id: str):
        super().__init__(
            event_type="workflow_started",
            workflow_id=workflow_id,
            execution_id=execution_id,
        )


class WorkflowCompletedEvent(LifecycleEvent):
    def __init__(self, workflow_id: str, execution_id: str, result: Optional[Dict[str, Any]] = None):
        data = {"result": result} if result else {}
        super().__init__(
            event_type="workflow_completed",
            workflow_id=workflow_id,
            execution_id=execution_id,
            data=data,
        )


class WorkflowPausedEvent(LifecycleEvent):
    def __init__(self, workflow_id: str, execution_id: str, reason: Optional[str] = None):
        data = {"reason": reason} if reason else {}
        super().__init__(
            event_type="workflow_paused",
            workflow_id=workflow_id,
            execution_id=execution_id,
            data=data,
        )


class WorkflowResumedEvent(LifecycleEvent):
    def __init__(self, workflow_id: str, execution_id: str):
        super().__init__(
            event_type="workflow_resumed",
            workflow_id=workflow_id,
            execution_id=execution_id,
        )


class WorkflowFailedEvent(LifecycleEvent):
    def __init__(self, workflow_id: str, execution_id: str, error: str):
        super().__init__(
            event_type="workflow_failed",
            workflow_id=workflow_id,
            execution_id=execution_id,
            data={"error": error},
        )


@dataclass
class NodeExecutionEvent(WorkflowEvent):
    node_id: Optional[str] = None
    node_name: Optional[str] = None

    def __init__(
        self,
        event_type: str,
        workflow_id: str,
        execution_id: str,
        node_id: Optional[str] = None,
        node_name: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        data: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            event_type=event_type,
            workflow_id=workflow_id,
            execution_id=execution_id,
            timestamp=timestamp or datetime.now(),
            data=data or {},
        )
        self.node_id = node_id
        self.node_name = node_name


class NodeStartedEvent(NodeExecutionEvent):
    def __init__(self, workflow_id: str, execution_id: str, node_id: str, node_name: str):
        super().__init__(
            event_type="node_started",
            workflow_id=workflow_id,
            execution_id=execution_id,
            node_id=node_id,
            node_name=node_name,
        )


class NodeCompletedEvent(NodeExecutionEvent):
    def __init__(
        self,
        workflow_id: str,
        execution_id: str,
        node_id: str,
        node_name: str,
        output: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            event_type="node_completed",
            workflow_id=workflow_id,
            execution_id=execution_id,
            node_id=node_id,
            node_name=node_name,
            data={"output": output} if output else {},
        )


class NodeFailedEvent(NodeExecutionEvent):
    def __init__(
        self,
        workflow_id: str,
        execution_id: str,
        node_id: str,
        node_name: str,
        error: str,
    ):
        super().__init__(
            event_type="node_failed",
            workflow_id=workflow_id,
            execution_id=execution_id,
            node_id=node_id,
            node_name=node_name,
            data={"error": error},
        )


class EventListener(ABC):
    @abstractmethod
    def on_event(self, event: WorkflowEvent) -> None:
        pass


class CallableEventListener(EventListener):
    def __init__(self, callback: Callable[[WorkflowEvent], None]):
        self._callback = callback

    def on_event(self, event: WorkflowEvent) -> None:
        self._callback(event)


class WorkflowEventListener:
    def __init__(self):
        self._listeners: Dict[str, List[EventListener]] = {
            "workflow_started": [],
            "workflow_completed": [],
            "workflow_paused": [],
            "workflow_resumed": [],
            "workflow_failed": [],
            "node_started": [],
            "node_completed": [],
            "node_failed": [],
        }

    def register(self, event_type: str, listener: EventListener) -> None:
        if event_type in self._listeners:
            self._listeners[event_type].append(listener)

    def unregister(self, event_type: str, listener: EventListener) -> bool:
        if event_type in self._listeners:
            try:
                self._listeners[event_type].remove(listener)
                return True
            except ValueError:
                pass
        return False

    def register_callback(self, event_type: str, callback: Callable[[WorkflowEvent], None]) -> None:
        listener = CallableEventListener(callback)
        self.register(event_type, listener)

    def emit(self, event: WorkflowEvent) -> None:
        event_type = event.event_type
        if event_type in self._listeners:
            for listener in self._listeners[event_type]:
                try:
                    listener.on_event(event)
                except Exception as e:
                    pass

    def emit_workflow_started(self, workflow_id: str, execution_id: str) -> None:
        event = WorkflowStartedEvent(workflow_id, execution_id)
        self.emit(event)

    def emit_workflow_completed(
        self, workflow_id: str, execution_id: str, result: Optional[Dict[str, Any]] = None
    ) -> None:
        event = WorkflowCompletedEvent(workflow_id, execution_id, result)
        self.emit(event)

    def emit_workflow_paused(
        self, workflow_id: str, execution_id: str, reason: Optional[str] = None
    ) -> None:
        event = WorkflowPausedEvent(workflow_id, execution_id, reason)
        self.emit(event)

    def emit_workflow_resumed(self, workflow_id: str, execution_id: str) -> None:
        event = WorkflowResumedEvent(workflow_id, execution_id)
        self.emit(event)

    def emit_workflow_failed(self, workflow_id: str, execution_id: str, error: str) -> None:
        event = WorkflowFailedEvent(workflow_id, execution_id, error)
        self.emit(event)

    def emit_node_started(
        self, workflow_id: str, execution_id: str, node_id: str, node_name: str
    ) -> None:
        event = NodeStartedEvent(workflow_id, execution_id, node_id, node_name)
        self.emit(event)

    def emit_node_completed(
        self,
        workflow_id: str,
        execution_id: str,
        node_id: str,
        node_name: str,
        output: Optional[Dict[str, Any]] = None,
    ) -> None:
        event = NodeCompletedEvent(workflow_id, execution_id, node_id, node_name, output)
        self.emit(event)

    def emit_node_failed(
        self,
        workflow_id: str,
        execution_id: str,
        node_id: str,
        node_name: str,
        error: str,
    ) -> None:
        event = NodeFailedEvent(workflow_id, execution_id, node_id, node_name, error)
        self.emit(event)
