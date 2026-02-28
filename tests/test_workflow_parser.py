"""Test workflow parser"""

import json
import pytest
from nanoclaw.workflow.models import (
    Edge,
    Node,
    NodeType,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStatus,
)
from nanoclaw.workflow.parser import (
    WorkflowParser,
    WorkflowExecutionManager,
    WorkflowValidationError,
    CycleDetectedError,
    InvalidWorkflowError,
)


class TestWorkflowParser:
    """Test WorkflowParser"""

    def setup_method(self):
        """Set up test environment"""
        self.parser = WorkflowParser()

    def test_parse_from_dict(self):
        """Test parsing workflow from dictionary"""
        workflow_data = {
            "id": "workflow1",
            "name": "Test Workflow",
            "description": "A test workflow",
            "nodes": [
                {"id": "node1", "type": "agent", "name": "Agent Node"},
                {"id": "node2", "type": "logic", "name": "Logic Node"},
            ],
            "edges": [{"source": "node1", "target": "node2"}],
            "entry_point": "node1",
        }
        workflow = self.parser.parse(workflow_data)
        assert workflow.id == "workflow1"
        assert workflow.name == "Test Workflow"
        assert len(workflow.nodes) == 2
        assert len(workflow.edges) == 1

    def test_parse_from_json(self):
        """Test parsing workflow from JSON string"""
        json_str = json.dumps({
            "id": "workflow1",
            "name": "Test Workflow",
            "nodes": [
                {"id": "node1", "type": "agent", "name": "Agent Node"},
            ],
            "edges": [],
        })
        workflow = self.parser.parse(json_str, format="json")
        assert workflow.id == "workflow1"
        assert len(workflow.nodes) == 1

    def test_parse_json_auto_detect(self):
        """Test auto-detecting JSON format"""
        json_str = '{"id": "workflow1", "name": "Test", "nodes": [], "edges": []}'
        workflow = self.parser.parse(json_str)
        assert workflow.id == "workflow1"

    def test_parse_yaml(self):
        """Test parsing workflow from YAML string"""
        yaml_str = """
id: workflow1
name: Test Workflow
nodes:
  - id: node1
    type: agent
    name: Agent Node
edges: []
"""
        workflow = self.parser.parse(yaml_str, format="yaml")
        assert workflow.id == "workflow1"
        assert len(workflow.nodes) == 1

    def test_parse_with_node_config(self):
        """Test parsing with node configuration"""
        workflow_data = {
            "id": "workflow1",
            "name": "Test Workflow",
            "nodes": [
                {
                    "id": "node1",
                    "type": "agent",
                    "name": "Agent Node",
                    "config": {"model": "gpt-4"},
                    "inputs": {"prompt": "Hello"},
                    "outputs": {"result": "Hi"},
                }
            ],
            "edges": [],
        }
        workflow = self.parser.parse(workflow_data)
        node = workflow.nodes[0]
        assert node.config == {"model": "gpt-4"}
        assert node.inputs == {"prompt": "Hello"}
        assert node.outputs == {"result": "Hi"}

    def test_parse_with_edge_condition(self):
        """Test parsing edge with condition"""
        workflow_data = {
            "id": "workflow1",
            "name": "Test Workflow",
            "nodes": [
                {"id": "node1", "type": "agent", "name": "Agent Node"},
                {"id": "node2", "type": "logic", "name": "Logic Node"},
            ],
            "edges": [
                {
                    "id": "edge1",
                    "source": "node1",
                    "target": "node2",
                    "condition": "data.value == true",
                }
            ],
        }
        workflow = self.parser.parse(workflow_data)
        edge = workflow.edges[0]
        assert edge.condition == "data.value == true"

    def test_parse_with_metadata(self):
        """Test parsing with metadata"""
        workflow_data = {
            "id": "workflow1",
            "name": "Test Workflow",
            "nodes": [],
            "edges": [],
            "metadata": {"version": "1.0", "author": "test"},
        }
        workflow = self.parser.parse(workflow_data)
        assert workflow.metadata == {"version": "1.0", "author": "test"}


class TestWorkflowValidation:
    """Test workflow validation"""

    def setup_method(self):
        """Set up test environment"""
        self.parser = WorkflowParser()

    def test_validate_valid_workflow(self):
        """Test validating a valid workflow"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            ],
            edges=[Edge(id="edge1", source="node1", target="node2")],
        )
        errors = self.parser.validate(workflow)
        assert errors == []

    def test_validate_missing_id(self):
        """Test validation with missing id"""
        workflow = WorkflowDefinition(
            id="",
            name="Test Workflow",
            nodes=[Node(id="node1", type=NodeType.AGENT, name="Agent Node")],
        )
        errors = self.parser.validate(workflow)
        assert "Workflow must have id and name" in errors

    def test_validate_missing_name(self):
        """Test validation with missing name"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="",
            nodes=[Node(id="node1", type=NodeType.AGENT, name="Agent Node")],
        )
        errors = self.parser.validate(workflow)
        assert "Workflow must have id and name" in errors

    def test_validate_no_nodes(self):
        """Test validation with no nodes"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[],
        )
        errors = self.parser.validate(workflow)
        assert "Workflow must have at least one node" in errors

    def test_validate_duplicate_node_ids(self):
        """Test validation with duplicate node IDs"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node1", type=NodeType.LOGIC, name="Logic Node"),
            ],
        )
        errors = self.parser.validate(workflow)
        assert "Duplicate node IDs found" in errors

    def test_validate_invalid_edge_source(self):
        """Test validation with invalid edge source"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[Node(id="node1", type=NodeType.AGENT, name="Agent Node")],
            edges=[Edge(id="edge1", source="nonexistent", target="node1")],
        )
        errors = self.parser.validate(workflow)
        assert any("not found in nodes" in err for err in errors)

    def test_validate_disconnected_node(self):
        """Test validation with disconnected node"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            ],
            edges=[],
        )
        errors = self.parser.validate(workflow)
        assert any("Disconnected node" in err for err in errors)


class TestTopologicalSort:
    """Test topological sorting"""

    def setup_method(self):
        """Set up test environment"""
        self.parser = WorkflowParser()

    def test_topological_sort_linear(self):
        """Test topological sort with linear workflow"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
                Node(id="node3", type=NodeType.CONDITION, name="Condition Node"),
            ],
            edges=[
                Edge(id="edge1", source="node1", target="node2"),
                Edge(id="edge2", source="node2", target="node3"),
            ],
        )
        sorted_nodes = self.parser.topological_sort(workflow)
        assert len(sorted_nodes) == 3
        node1_idx = sorted_nodes.index("node1")
        node2_idx = sorted_nodes.index("node2")
        node3_idx = sorted_nodes.index("node3")
        assert node1_idx < node2_idx < node3_idx

    def test_topological_sort_parallel(self):
        """Test topological sort with parallel branches"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
                Node(id="node3", type=NodeType.CONDITION, name="Condition Node"),
            ],
            edges=[
                Edge(id="edge1", source="node1", target="node2"),
                Edge(id="edge2", source="node1", target="node3"),
            ],
        )
        sorted_nodes = self.parser.topological_sort(workflow)
        assert len(sorted_nodes) == 3
        assert sorted_nodes.index("node1") < sorted_nodes.index("node2")
        assert sorted_nodes.index("node1") < sorted_nodes.index("node3")

    def test_topological_sort_with_cycle(self):
        """Test topological sort with cycle detection"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
                Node(id="node3", type=NodeType.CONDITION, name="Condition Node"),
            ],
            edges=[
                Edge(id="edge1", source="node1", target="node2"),
                Edge(id="edge2", source="node2", target="node3"),
                Edge(id="edge3", source="node3", target="node1"),
            ],
        )
        with pytest.raises(CycleDetectedError):
            self.parser.topological_sort(workflow)

    def test_get_execution_order_with_entry_point(self):
        """Test getting execution order with entry point"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            ],
            edges=[Edge(id="edge1", source="node1", target="node2")],
            entry_point="node1",
        )
        order = self.parser.get_execution_order(workflow)
        assert order[0] == "node1"


class TestWorkflowExport:
    """Test workflow export"""

    def setup_method(self):
        """Set up test environment"""
        self.parser = WorkflowParser()

    def test_export_to_json(self):
        """Test exporting workflow to JSON"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            description="A test workflow",
            nodes=[
                Node(
                    id="node1",
                    type=NodeType.AGENT,
                    name="Agent Node",
                    config={"key": "value"},
                )
            ],
            edges=[Edge(id="edge1", source="node1", target="node2")],
            entry_point="node1",
        )
        json_str = self.parser.export(workflow, format="json")
        data = json.loads(json_str)
        assert data["id"] == "workflow1"
        assert data["name"] == "Test Workflow"
        assert len(data["nodes"]) == 1

    def test_export_to_dict(self):
        """Test exporting workflow to dict"""
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[Node(id="node1", type=NodeType.AGENT, name="Agent Node")],
            edges=[],
        )
        data = self.parser.export(workflow, format=None)
        assert isinstance(data, dict)
        assert data["id"] == "workflow1"


class TestWorkflowExecutionManager:
    """Test WorkflowExecutionManager"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = WorkflowExecutionManager()

    def test_create_execution(self):
        """Test creating an execution"""
        execution = self.manager.create_execution(
            workflow_id="workflow1",
            execution_id="exec1",
            initial_context={"key": "value"},
        )
        assert execution.id == "exec1"
        assert execution.workflow_id == "workflow1"
        assert execution.status == WorkflowStatus.PENDING
        assert execution.context == {"key": "value"}

    def test_get_execution(self):
        """Test getting an execution"""
        self.manager.create_execution("workflow1", "exec1")
        execution = self.manager.get_execution("exec1")
        assert execution is not None
        assert execution.id == "exec1"

    def test_get_nonexistent_execution(self):
        """Test getting a nonexistent execution"""
        execution = self.manager.get_execution("nonexistent")
        assert execution is None

    def test_update_status(self):
        """Test updating execution status"""
        self.manager.create_execution("workflow1", "exec1")
        self.manager.update_status("exec1", WorkflowStatus.RUNNING, current_node="node1")
        execution = self.manager.get_execution("exec1")
        assert execution.status == WorkflowStatus.RUNNING
        assert execution.current_node == "node1"

    def test_update_context(self):
        """Test updating execution context"""
        self.manager.create_execution("workflow1", "exec1")
        self.manager.update_context("exec1", {"key": "new_value"})
        execution = self.manager.get_execution("exec1")
        assert execution.context == {"key": "new_value"}

    def test_list_executions(self):
        """Test listing executions"""
        self.manager.create_execution("workflow1", "exec1")
        self.manager.create_execution("workflow1", "exec2")
        self.manager.create_execution("workflow2", "exec3")
        executions = self.manager.list_executions()
        assert len(executions) == 3

    def test_list_executions_by_workflow(self):
        """Test listing executions by workflow"""
        self.manager.create_execution("workflow1", "exec1")
        self.manager.create_execution("workflow1", "exec2")
        self.manager.create_execution("workflow2", "exec3")
        executions = self.manager.list_executions(workflow_id="workflow1")
        assert len(executions) == 2

    def test_list_executions_by_status(self):
        """Test listing executions by status"""
        self.manager.create_execution("workflow1", "exec1")
        self.manager.create_execution("workflow1", "exec2")
        self.manager.update_status("exec1", WorkflowStatus.RUNNING)
        executions = self.manager.list_executions(status=WorkflowStatus.RUNNING)
        assert len(executions) == 1

    def test_delete_execution(self):
        """Test deleting an execution"""
        self.manager.create_execution("workflow1", "exec1")
        result = self.manager.delete_execution("exec1")
        assert result is True
        assert self.manager.get_execution("exec1") is None

    def test_delete_nonexistent_execution(self):
        """Test deleting a nonexistent execution"""
        result = self.manager.delete_execution("nonexistent")
        assert result is False
