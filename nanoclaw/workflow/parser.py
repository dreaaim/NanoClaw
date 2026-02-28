from __future__ import annotations

import json
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Union

try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

from .models import (
    Edge,
    Node,
    NodeType,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStatus,
)
from .events import WorkflowEventListener


class WorkflowValidationError(Exception):
    pass


class CycleDetectedError(WorkflowValidationError):
    def __init__(self, node_ids: List[str]):
        self.node_ids = node_ids
        super().__init__(f"Cycle detected in workflow: {' -> '.join(node_ids)}")


class InvalidWorkflowError(WorkflowValidationError):
    pass


class DisconnectedNodeError(WorkflowValidationError):
    def __init__(self, node_id: str):
        self.node_id = node_id
        super().__init__(f"Disconnected node found: {node_id}")


class MultipleEntryPointsError(WorkflowValidationError):
    def __init__(self, entry_points: List[str]):
        self.entry_points = entry_points
        super().__init__(f"Multiple entry points found: {', '.join(entry_points)}")


class WorkflowParser:
    def __init__(self):
        self._event_listener: Optional[WorkflowEventListener] = None

    def set_event_listener(self, listener: WorkflowEventListener) -> None:
        self._event_listener = listener

    def parse(
        self, workflow_def: Union[str, Dict[str, Any]], format: Optional[str] = None
    ) -> WorkflowDefinition:
        if isinstance(workflow_def, dict):
            return self._parse_dict(workflow_def)

        if format == "json" or (format is None and workflow_def.strip().startswith("{")):
            return self._parse_json(workflow_def)
        elif format == "yaml" or (
            format is None and not workflow_def.strip().startswith("{")
        ):
            return self._parse_yaml(workflow_def)
        else:
            try:
                return self._parse_json(workflow_def)
            except json.JSONDecodeError:
                if YAML_AVAILABLE:
                    return self._parse_yaml(workflow_def)
                raise ValueError("Unable to parse workflow definition")

    def _parse_dict(self, data: Dict[str, Any]) -> WorkflowDefinition:
        nodes = []
        for node_data in data.get("nodes", []):
            node = Node(
                id=node_data["id"],
                type=NodeType(node_data.get("type", "logic")),
                name=node_data.get("name", node_data["id"]),
                config=node_data.get("config", {}),
                inputs=node_data.get("inputs", {}),
                outputs=node_data.get("outputs", {}),
            )
            nodes.append(node)

        edges = []
        for edge_data in data.get("edges", []):
            edge = Edge(
                id=edge_data.get("id", f"{edge_data['source']}->{edge_data['target']}"),
                source=edge_data["source"],
                target=edge_data["target"],
                condition=edge_data.get("condition"),
            )
            edges.append(edge)

        return WorkflowDefinition(
            id=data["id"],
            name=data.get("name", data["id"]),
            description=data.get("description", ""),
            nodes=nodes,
            edges=edges,
            entry_point=data.get("entry_point"),
            metadata=data.get("metadata", {}),
        )

    def _parse_json(self, workflow_def: str) -> WorkflowDefinition:
        data = json.loads(workflow_def)
        return self._parse_dict(data)

    def _parse_yaml(self, workflow_def: str) -> WorkflowDefinition:
        if not YAML_AVAILABLE:
            raise ImportError("PyYAML is not installed. Install with: pip install pyyaml")
        data = yaml.safe_load(workflow_def)
        return self._parse_dict(data)

    def validate(self, workflow: WorkflowDefinition) -> List[str]:
        errors = []

        if not workflow.id or not workflow.name:
            errors.append("Workflow must have id and name")

        if not workflow.nodes:
            errors.append("Workflow must have at least one node")
            return errors

        node_ids = {node.id for node in workflow.nodes}
        if len(node_ids) != len(workflow.nodes):
            errors.append("Duplicate node IDs found")

        for edge in workflow.edges:
            if edge.source not in node_ids:
                errors.append(f"Edge source '{edge.source}' not found in nodes")
            if edge.target not in node_ids:
                errors.append(f"Edge target '{edge.target}' not found in nodes")

        cycle_error = self._check_cycle(workflow)
        if cycle_error:
            errors.append(cycle_error)

        disconnected = self._find_disconnected_nodes(workflow)
        if disconnected:
            for node_id in disconnected:
                errors.append(f"Disconnected node: {node_id}")

        return errors

    def _check_cycle(self, workflow: WorkflowDefinition) -> Optional[str]:
        graph = defaultdict(list)
        for edge in workflow.edges:
            graph[edge.source].append(edge.target)

        in_degree = {node.id: 0 for node in workflow.nodes}
        for edge in workflow.edges:
            in_degree[edge.target] += 1

        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        visited_count = 0

        while queue:
            current = queue.popleft()
            visited_count += 1
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if visited_count != len(workflow.nodes):
            cycle_nodes = [
                node_id for node_id, degree in in_degree.items() if degree > 0
            ]
            return f"Cycle detected involving nodes: {', '.join(cycle_nodes)}"

        return None

    def _find_disconnected_nodes(self, workflow: WorkflowDefinition) -> List[str]:
        if not workflow.nodes:
            return []

        connected_nodes = set()
        for edge in workflow.edges:
            connected_nodes.add(edge.source)
            connected_nodes.add(edge.target)

        disconnected = []
        for node in workflow.nodes:
            if node.id not in connected_nodes:
                disconnected.append(node.id)

        return disconnected

    def topological_sort(self, workflow: WorkflowDefinition) -> List[str]:
        graph = defaultdict(list)
        in_degree = {node.id: 0 for node in workflow.nodes}

        for edge in workflow.edges:
            graph[edge.source].append(edge.target)
            in_degree[edge.target] += 1

        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        sorted_nodes = []

        while queue:
            current = queue.popleft()
            sorted_nodes.append(current)
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(sorted_nodes) != len(workflow.nodes):
            raise CycleDetectedError(
                [node_id for node_id in in_degree if in_degree[node_id] > 0]
            )

        return sorted_nodes

    def get_execution_order(self, workflow: WorkflowDefinition) -> List[str]:
        if workflow.entry_point:
            return self._get_execution_order_from_entry(workflow)
        return self.topological_sort(workflow)

    def _get_execution_order_from_entry(self, workflow: WorkflowDefinition) -> List[str]:
        if not workflow.entry_point:
            return self.topological_sort(workflow)

        visited = set()
        order = []

        def visit(node_id: str):
            if node_id in visited:
                return
            visited.add(node_id)
            for edge in workflow.get_edges_from_node(node_id):
                visit(edge.target)
            order.append(node_id)

        visit(workflow.entry_point)
        return list(reversed(order))

    def export(
        self, workflow: WorkflowDefinition, format: str = "json"
    ) -> Union[str, Dict[str, Any]]:
        data = {
            "id": workflow.id,
            "name": workflow.name,
            "description": workflow.description,
            "nodes": [
                {
                    "id": node.id,
                    "type": node.type.value,
                    "name": node.name,
                    "config": node.config,
                    "inputs": node.inputs,
                    "outputs": node.outputs,
                }
                for node in workflow.nodes
            ],
            "edges": [
                {
                    "id": edge.id,
                    "source": edge.source,
                    "target": edge.target,
                    "condition": edge.condition,
                }
                for edge in workflow.edges
            ],
            "entry_point": workflow.entry_point,
            "metadata": workflow.metadata,
        }

        if format == "yaml":
            if not YAML_AVAILABLE:
                raise ImportError("PyYAML is not installed")
            return yaml.dump(data, default_flow_style=False, sort_keys=False)
        elif format == "json":
            return json.dumps(data, indent=2)
        else:
            return data


class WorkflowExecutionManager:
    def __init__(self):
        self._executions: Dict[str, WorkflowExecution] = {}
        self._event_listener: Optional[WorkflowEventListener] = None

    def set_event_listener(self, listener: WorkflowEventListener) -> None:
        self._event_listener = listener

    def create_execution(
        self, workflow_id: str, execution_id: str, initial_context: Optional[Dict[str, Any]] = None
    ) -> WorkflowExecution:
        execution = WorkflowExecution(
            id=execution_id,
            workflow_id=workflow_id,
            status=WorkflowStatus.PENDING,
            context=initial_context or {},
        )
        self._executions[execution_id] = execution
        return execution

    def get_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        return self._executions.get(execution_id)

    def update_status(
        self,
        execution_id: str,
        status: WorkflowStatus,
        current_node: Optional[str] = None,
        error: Optional[str] = None,
    ) -> None:
        if execution_id in self._executions:
            execution = self._executions[execution_id]
            execution.status = status
            if current_node is not None:
                execution.current_node = current_node
            if error is not None:
                execution.error = error

    def update_context(self, execution_id: str, context: Dict[str, Any]) -> None:
        if execution_id in self._executions:
            self._executions[execution_id].context.update(context)

    def list_executions(
        self, workflow_id: Optional[str] = None, status: Optional[WorkflowStatus] = None
    ) -> List[WorkflowExecution]:
        executions = list(self._executions.values())
        if workflow_id:
            executions = [e for e in executions if e.workflow_id == workflow_id]
        if status:
            executions = [e for e in executions if e.status == status]
        return executions

    def delete_execution(self, execution_id: str) -> bool:
        if execution_id in self._executions:
            del self._executions[execution_id]
            return True
        return False
