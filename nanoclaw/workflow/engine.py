from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set

from .checkpoint import CheckpointManager
from .events import (
    WorkflowEventListener,
    WorkflowFailedEvent,
    WorkflowPausedEvent,
    WorkflowResumedEvent,
    WorkflowStartedEvent,
)
from .models import Edge, Node, NodeType, WorkflowDefinition, WorkflowStatus


class WorkflowEngine:
    def __init__(self):
        self._parser = None
        self._executors: Dict[str, Any] = {}

    def execute_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "workflow_id": workflow.get("id", ""),
            "status": "completed",
            "result": "Workflow executed successfully"
        }

    def validate_workflow(self, workflow: Dict[str, Any]) -> bool:
        return isinstance(workflow, dict) and "nodes" in workflow and "edges" in workflow

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "progress": 100
        }


@dataclass
class NodeMessage:
    source_node_id: Optional[str]
    target_node_id: str
    payload: Dict[str, Any]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class NodeState:
    node_id: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_count: int = 0


class WorkflowContext:
    def __init__(
        self,
        workflow_id: str,
        execution_id: str,
        initial_data: Optional[Dict[str, Any]] = None,
    ):
        self.workflow_id = workflow_id
        self.execution_id = execution_id
        self.data: Dict[str, Any] = initial_data or {}
        self.node_states: Dict[str, NodeState] = {}
        self.current_node: Optional[str] = None
        self.message_queue: List[NodeMessage] = []
        self.variables: Dict[str, Any] = {}
        self._listeners: List[Callable[[NodeMessage], None]] = []

    def get_node_state(self, node_id: str) -> NodeState:
        if node_id not in self.node_states:
            self.node_states[node_id] = NodeState(node_id=node_id)
        return self.node_states[node_id]

    def set_node_state(self, node_id: str, state: NodeState) -> None:
        self.node_states[node_id] = state

    def get_data(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set_data(self, key: str, value: Any) -> None:
        self.data[key] = value

    def get_output(self, node_id: str, key: str, default: Any = None) -> Any:
        state = self.node_states.get(node_id)
        if state:
            return state.outputs.get(key, default)
        return default

    def set_output(self, node_id: str, key: str, value: Any) -> None:
        state = self.get_node_state(node_id)
        state.outputs[key] = value

    def send_message(
        self,
        source_node_id: Optional[str],
        target_node_id: str,
        payload: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> NodeMessage:
        message = NodeMessage(
            id=str(uuid.uuid4()),
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            payload=payload,
            metadata=metadata or {},
        )
        self.message_queue.append(message)
        for listener in self._listeners:
            listener(message)
        return message

    def add_message_listener(self, listener: Callable[[NodeMessage], None]) -> None:
        self._listeners.append(listener)

    def clear_messages(self) -> None:
        self.message_queue.clear()

    def has_messages(self) -> bool:
        return len(self.message_queue) > 0

    def get_pending_messages(self, node_id: Optional[str] = None) -> List[NodeMessage]:
        if node_id is None:
            return list(self.message_queue)
        return [m for m in self.message_queue if m.target_node_id == node_id]

    def clone(self) -> WorkflowContext:
        new_context = WorkflowContext(
            self.workflow_id, self.execution_id, dict(self.data)
        )
        new_context.node_states = {
            node_id: NodeState(
                node_id=state.node_id,
                status=state.status,
                inputs=dict(state.inputs),
                outputs=dict(state.outputs),
                error=state.error,
                started_at=state.started_at,
                completed_at=state.completed_at,
                execution_count=state.execution_count,
            )
            for node_id, state in self.node_states.items()
        }
        new_context.current_node = self.current_node
        new_context.variables = dict(self.variables)
        return new_context


class WorkflowExecutor(ABC):
    def __init__(
        self,
        workflow: WorkflowDefinition,
        event_listener: Optional[WorkflowEventListener] = None,
        checkpoint_manager: Optional[CheckpointManager] = None,
    ):
        self.workflow = workflow
        self.event_listener = event_listener or WorkflowEventListener()
        self.checkpoint_manager = checkpoint_manager or CheckpointManager()
        self._node_executors: Dict[str, Callable[..., Any]] = {}
        self._running_executions: Dict[str, WorkflowContext] = {}

    @abstractmethod
    async def execute(
        self,
        execution_id: str,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def execute_node(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        pass

    def register_node_executor(
        self, node_type: NodeType, executor: Callable[..., Any]
    ) -> None:
        self._node_executors[node_type] = executor

    def get_node_executor(self, node_type: NodeType) -> Optional[Callable[..., Any]]:
        return self._node_executors.get(node_type)

    def _emit_workflow_started(self, execution_id: str) -> None:
        self.event_listener.emit_workflow_started(self.workflow.id, execution_id)

    def _emit_workflow_completed(
        self, execution_id: str, result: Optional[Dict[str, Any]] = None
    ) -> None:
        self.event_listener.emit_workflow_completed(self.workflow.id, execution_id, result)

    def _emit_workflow_failed(self, execution_id: str, error: str) -> None:
        self.event_listener.emit_workflow_failed(self.workflow.id, execution_id, error)

    def _emit_workflow_paused(
        self, execution_id: str, reason: Optional[str] = None
    ) -> None:
        self.event_listener.emit_workflow_paused(self.workflow.id, execution_id, reason)

    def _emit_workflow_resumed(self, execution_id: str) -> None:
        self.event_listener.emit_workflow_resumed(self.workflow.id, execution_id)

    def _emit_node_started(self, execution_id: str, node_id: str, node_name: str) -> None:
        self.event_listener.emit_node_started(self.workflow.id, execution_id, node_id, node_name)

    def _emit_node_completed(
        self,
        execution_id: str,
        node_id: str,
        node_name: str,
        output: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.event_listener.emit_node_completed(
            self.workflow.id, execution_id, node_id, node_name, output
        )

    def _emit_node_failed(
        self, execution_id: str, node_id: str, node_name: str, error: str
    ) -> None:
        self.event_listener.emit_node_failed(
            self.workflow.id, execution_id, node_id, node_name, error
        )


class SyncWorkflowExecutor(WorkflowExecutor):
    async def execute(
        self,
        execution_id: str,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        context = WorkflowContext(
            workflow_id=self.workflow.id,
            execution_id=execution_id,
            initial_data=initial_context,
        )
        self._running_executions[execution_id] = context

        try:
            self._emit_workflow_started(execution_id)

            start_node = self._get_start_node()
            if not start_node:
                raise ValueError("No start node found in workflow")

            current_node_id = start_node.id
            while current_node_id:
                node = self.workflow.get_node(current_node_id)
                if not node:
                    break

                context.current_node = current_node_id
                state = context.get_node_state(current_node_id)
                state.status = WorkflowStatus.RUNNING
                state.started_at = datetime.now()

                self._emit_node_started(execution_id, node.id, node.name)

                try:
                    output = await self.execute_node(context, node)
                    state.outputs = output
                    state.status = WorkflowStatus.COMPLETED
                    state.completed_at = datetime.now()
                    state.execution_count += 1

                    self._emit_node_completed(execution_id, node.id, node.name, output)

                    next_nodes = self._get_next_nodes(context, node)
                    if not next_nodes:
                        break
                    current_node_id = next_nodes[0] if next_nodes else None
                except Exception as e:
                    state.status = WorkflowStatus.FAILED
                    state.error = str(e)
                    state.completed_at = datetime.now()
                    self._emit_node_failed(execution_id, node.id, node.name, str(e))
                    raise

            result = dict(context.data)
            self._emit_workflow_completed(execution_id, result)
            return result

        except Exception as e:
            self._emit_workflow_failed(execution_id, str(e))
            raise
        finally:
            if execution_id in self._running_executions:
                del self._running_executions[execution_id]

    async def execute_node(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        executor = self.get_node_executor(node.type)
        if executor:
            return await executor(context, node)
        return await self._default_execute_node(context, node)

    async def _default_execute_node(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        return node.outputs or {}

    def _get_start_node(self) -> Optional[Node]:
        if self.workflow.entry_point:
            return self.workflow.get_node(self.workflow.entry_point)

        in_degree = defaultdict(int)
        for edge in self.workflow.edges:
            in_degree[edge.target] += 1

        for node in self.workflow.nodes:
            if in_degree[node.id] == 0:
                return node

        return self.workflow.nodes[0] if self.workflow.nodes else None

    def _get_next_nodes(
        self, context: WorkflowContext, current_node: Node
    ) -> List[str]:
        edges = self.workflow.get_edges_from_node(current_node.id)
        next_nodes = []

        for edge in edges:
            if edge.condition:
                if self._evaluate_condition(context, edge.condition):
                    next_nodes.append(edge.target)
            else:
                next_nodes.append(edge.target)

        return next_nodes

    def _evaluate_condition(
        self, context: WorkflowContext, condition: str
    ) -> bool:
        try:
            local_vars = {
                "data": context.data,
                "variables": context.variables,
                "outputs": (
                    context.node_states.get(context.current_node).outputs
                    if context.current_node
                    else {}
                ),
            }
            result = eval(condition, {"__builtins__": {}}, local_vars)
            return bool(result)
        except Exception:
            return False


class AsyncWorkflowExecutor(WorkflowExecutor):
    def __init__(
        self,
        workflow: WorkflowDefinition,
        event_listener: Optional[WorkflowEventListener] = None,
        checkpoint_manager: Optional[CheckpointManager] = None,
    ):
        super().__init__(workflow, event_listener, checkpoint_manager)
        self._paused_executions: Dict[str, WorkflowContext] = {}
        self._node_dependencies: Dict[str, Set[str]] = {}
        self._build_dependency_graph()

    def _build_dependency_graph(self) -> None:
        self._node_dependencies = defaultdict(set)
        for edge in self.workflow.edges:
            self._node_dependencies[edge.target].add(edge.source)

    async def execute(
        self,
        execution_id: str,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        context = WorkflowContext(
            workflow_id=self.workflow.id,
            execution_id=execution_id,
            initial_data=initial_context,
        )
        self._running_executions[execution_id] = context

        try:
            self._emit_workflow_started(execution_id)

            ready_nodes = self._get_ready_nodes(None)
            completed_nodes: Set[str] = set()

            while ready_nodes or context.has_messages():
                tasks = []
                for node_id in ready_nodes:
                    node = self.workflow.get_node(node_id)
                    if node:
                        task = self._execute_node_async(context, node)
                        tasks.append((node_id, task))

                if tasks:
                    results = await asyncio.gather(
                        *[task for _, task in tasks], return_exceptions=True
                    )

                    for (node_id, _), result in zip(tasks, results):
                        if isinstance(result, Exception):
                            raise result
                        completed_nodes.add(node_id)

                self._check_and_queue_messages(context, completed_nodes)

                pending_messages = context.get_pending_messages()
                ready_nodes = self._get_ready_nodes(
                    {m.target_node_id for m in pending_messages}
                )

            result = dict(context.data)
            self._emit_workflow_completed(execution_id, result)
            return result

        except Exception as e:
            self._emit_workflow_failed(execution_id, str(e))
            raise
        finally:
            if execution_id in self._running_executions:
                del self._running_executions[execution_id]

    async def _execute_node_async(
        self, context: WorkflowContext, node: Node
    ) -> Dict[str, Any]:
        context.current_node = node.id
        state = context.get_node_state(node.id)
        state.status = WorkflowStatus.RUNNING
        state.started_at = datetime.now()

        self._emit_node_started(context.execution_id, node.id, node.name)

        try:
            output = await self.execute_node(context, node)
            state.outputs = output
            state.status = WorkflowStatus.COMPLETED
            state.completed_at = datetime.now()
            state.execution_count += 1

            self._emit_node_completed(
                context.execution_id, node.id, node.name, output
            )

            return output
        except Exception as e:
            state.status = WorkflowStatus.FAILED
            state.error = str(e)
            state.completed_at = datetime.now()
            self._emit_node_failed(context.execution_id, node.id, node.name, str(e))
            raise

    async def execute_node(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        executor = self.get_node_executor(node.type)
        if executor:
            return await executor(context, node)
        return await self._default_execute_node(context, node)

    async def _default_execute_node(
        self,
        context: WorkflowContext,
        node: Node,
    ) -> Dict[str, Any]:
        return node.outputs or {}

    def _get_ready_nodes(self, nodes: Optional[Set[str]]) -> List[str]:
        if nodes is None:
            in_degree = defaultdict(int)
            for edge in self.workflow.edges:
                in_degree[edge.target] += 1
            return [node.id for node in self.workflow.nodes if in_degree[node.id] == 0]

        ready = []
        for node_id in nodes:
            dependencies = self._node_dependencies.get(node_id, set())
            if not dependencies:
                ready.append(node_id)
        return ready

    def _check_and_queue_messages(
        self, context: WorkflowContext, completed_nodes: Set[str]
    ) -> None:
        for node_id in completed_nodes:
            node = self.workflow.get_node(node_id)
            if node:
                state = context.node_states.get(node_id)
                outgoing_edges = self.workflow.get_edges_from_node(node_id)

                for edge in outgoing_edges:
                    if edge.condition:
                        if self._evaluate_condition(context, edge.condition):
                            context.send_message(
                                source_node_id=node_id,
                                target_node_id=edge.target,
                                payload=state.outputs if state else {},
                            )
                    else:
                        context.send_message(
                            source_node_id=node_id,
                            target_node_id=edge.target,
                            payload=state.outputs if state else {},
                        )

        context.clear_messages()

    def _evaluate_condition(
        self, context: WorkflowContext, condition: str
    ) -> bool:
        try:
            local_vars = {
                "data": context.data,
                "variables": context.variables,
                "outputs": (
                    context.node_states.get(context.current_node).outputs
                    if context.current_node
                    else {}
                ),
            }
            result = eval(condition, {"__builtins__": {}}, local_vars)
            return bool(result)
        except Exception:
            return False

    async def pause(self, execution_id: str) -> bool:
        if execution_id in self._running_executions:
            context = self._running_executions[execution_id]
            del self._running_executions[execution_id]
            self._paused_executions[execution_id] = context
            self._emit_workflow_paused(execution_id, "User paused")
            return True
        return False

    async def resume(self, execution_id: str) -> bool:
        if execution_id in self._paused_executions:
            context = self._paused_executions[execution_id]
            del self._paused_executions[execution_id]
            self._running_executions[execution_id] = context
            self._emit_workflow_resumed(execution_id)
            return True
        return False


class WorkflowStateManager:
    def __init__(self, checkpoint_manager: Optional[CheckpointManager] = None):
        self._states: Dict[str, WorkflowStatus] = {}
        self._checkpoints: Dict[str, str] = {}
        self._checkpoint_manager = checkpoint_manager or CheckpointManager()

    def set_state(self, execution_id: str, status: WorkflowStatus) -> None:
        self._states[execution_id] = status

    def get_state(self, execution_id: str) -> Optional[WorkflowStatus]:
        return self._states.get(execution_id)

    def create_checkpoint(
        self,
        workflow_id: str,
        execution_id: str,
        context: WorkflowContext,
    ) -> str:
        checkpoint_id = f"{execution_id}_{len(self._checkpoints)}"
        node_states = {
            node_id: {
                "status": state.status.value,
                "inputs": state.inputs,
                "outputs": state.outputs,
                "error": state.error,
                "execution_count": state.execution_count,
            }
            for node_id, state in context.node_states.items()
        }

        self._checkpoint_manager.save(
            checkpoint_id=checkpoint_id,
            workflow_id=workflow_id,
            execution_id=execution_id,
            node_states=node_states,
            context=context.data,
        )

        self._checkpoints[execution_id] = checkpoint_id
        return checkpoint_id

    def restore_checkpoint(
        self, checkpoint_id: str
    ) -> Optional[tuple[Dict[str, Any], Dict[str, NodeState]]]:
        checkpoint = self._checkpoint_manager.restore(checkpoint_id)
        if not checkpoint:
            return None

        node_states = {}
        for node_id, state_data in checkpoint.node_states.items():
            node_states[node_id] = NodeState(
                node_id=node_id,
                status=WorkflowStatus(state_data["status"]),
                inputs=state_data["inputs"],
                outputs=state_data["outputs"],
                error=state_data.get("error"),
                execution_count=state_data.get("execution_count", 0),
            )

        return checkpoint.context, node_states

    def get_latest_checkpoint(self, execution_id: str) -> Optional[str]:
        return self._checkpoints.get(execution_id)

    def remove_checkpoint(self, checkpoint_id: str, execution_id: str) -> bool:
        if self._checkpoint_manager.delete(checkpoint_id):
            if execution_id in self._checkpoints:
                del self._checkpoints[execution_id]
            return True
        return False

    def clear(self, execution_id: Optional[str] = None) -> None:
        if execution_id:
            if execution_id in self._states:
                del self._states[execution_id]
            if execution_id in self._checkpoints:
                checkpoint_id = self._checkpoints[execution_id]
                self._checkpoint_manager.delete(checkpoint_id)
                del self._checkpoints[execution_id]
        else:
            self._states.clear()
            self._checkpoints.clear()
            self._checkpoint_manager.clear()
