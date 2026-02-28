"""Test workflow data models"""

import pytest
from nanoclaw.workflow.models import (
    Node,
    Edge,
    NodeType,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStatus,
)


class TestNodeType:
    """Test NodeType enum"""

    def test_node_type_values(self):
        """Test NodeType enum values"""
        assert NodeType.AGENT.value == "agent"
        assert NodeType.LOGIC.value == "logic"
        assert NodeType.CONDITION.value == "condition"
        assert NodeType.PARALLEL.value == "parallel"

    def test_node_type_from_string(self):
        """Test creating NodeType from string"""
        assert NodeType("agent") == NodeType.AGENT
        assert NodeType("logic") == NodeType.LOGIC
        assert NodeType("condition") == NodeType.CONDITION
        assert NodeType("parallel") == NodeType.PARALLEL


class TestWorkflowStatus:
    """Test WorkflowStatus enum"""

    def test_workflow_status_values(self):
        """Test WorkflowStatus enum values"""
        assert WorkflowStatus.PENDING.value == "pending"
        assert WorkflowStatus.RUNNING.value == "running"
        assert WorkflowStatus.PAUSED.value == "paused"
        assert WorkflowStatus.COMPLETED.value == "completed"
        assert WorkflowStatus.FAILED.value == "failed"


class TestNode:
    """Test Node model"""

    def test_node_creation(self):
        """Test creating a Node"""
        node = Node(
            id="node1",
            type=NodeType.AGENT,
            name="Test Node",
            config={"key": "value"},
            inputs={"input1": "data"},
            outputs={"output1": "result"},
        )
        assert node.id == "node1"
        assert node.type == NodeType.AGENT
        assert node.name == "Test Node"
        assert node.config == {"key": "value"}
        assert node.inputs == {"input1": "data"}
        assert node.outputs == {"output1": "result"}

    def test_node_default_values(self):
        """Test Node with default values"""
        node = Node(id="node2", type=NodeType.LOGIC, name="Default Node")
        assert node.config == {}
        assert node.inputs == {}
        assert node.outputs == {}

    def test_node_hash(self):
        """Test Node hash"""
        node1 = Node(id="node1", type=NodeType.AGENT, name="Node 1")
        node2 = Node(id="node1", type=NodeType.AGENT, name="Node 1 Different")
        assert hash(node1) == hash(node2)

    def test_node_equality(self):
        """Test Node equality"""
        node1 = Node(id="node1", type=NodeType.AGENT, name="Node 1")
        node2 = Node(id="node1", type=NodeType.AGENT, name="Node 1 Different")
        node3 = Node(id="node2", type=NodeType.AGENT, name="Node 2")
        assert node1 == node2
        assert node1 != node3


class TestEdge:
    """Test Edge model"""

    def test_edge_creation(self):
        """Test creating an Edge"""
        edge = Edge(
            id="edge1",
            source="node1",
            target="node2",
            condition="data.value == true",
        )
        assert edge.id == "edge1"
        assert edge.source == "node1"
        assert edge.target == "node2"
        assert edge.condition == "data.value == true"

    def test_edge_without_condition(self):
        """Test Edge without condition"""
        edge = Edge(id="edge2", source="node1", target="node2")
        assert edge.condition is None

    def test_edge_hash(self):
        """Test Edge hash"""
        edge1 = Edge(id="edge1", source="node1", target="node2")
        edge2 = Edge(id="edge1", source="node3", target="node4")
        assert hash(edge1) == hash(edge2)


class TestWorkflowDefinition:
    """Test WorkflowDefinition model"""

    def test_workflow_definition_creation(self):
        """Test creating a WorkflowDefinition"""
        nodes = [
            Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
            Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
        ]
        edges = [Edge(id="edge1", source="node1", target="node2")]
        workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            description="A test workflow",
            nodes=nodes,
            edges=edges,
            entry_point="node1",
            metadata={"version": "1.0"},
        )
        assert workflow.id == "workflow1"
        assert workflow.name == "Test Workflow"
        assert workflow.description == "A test workflow"
        assert len(workflow.nodes) == 2
        assert len(workflow.edges) == 1
        assert workflow.entry_point == "node1"
        assert workflow.metadata == {"version": "1.0"}

    def test_get_node(self):
        """Test get_node method"""
        nodes = [
            Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
            Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
        ]
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=nodes
        )
        node = workflow.get_node("node1")
        assert node is not None
        assert node.id == "node1"
        assert workflow.get_node("nonexistent") is None

    def test_get_edges_from_node(self):
        """Test get_edges_from_node method"""
        nodes = [
            Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
            Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            Node(id="node3", type=NodeType.CONDITION, name="Condition Node"),
        ]
        edges = [
            Edge(id="edge1", source="node1", target="node2"),
            Edge(id="edge2", source="node1", target="node3"),
        ]
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=nodes, edges=edges
        )
        edges_from_node1 = workflow.get_edges_from_node("node1")
        assert len(edges_from_node1) == 2
        assert workflow.get_edges_from_node("node2") == []

    def test_get_edges_to_node(self):
        """Test get_edges_to_node method"""
        nodes = [
            Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
            Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            Node(id="node3", type=NodeType.CONDITION, name="Condition Node"),
        ]
        edges = [
            Edge(id="edge1", source="node1", target="node3"),
            Edge(id="edge2", source="node2", target="node3"),
        ]
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=nodes, edges=edges
        )
        edges_to_node3 = workflow.get_edges_to_node("node3")
        assert len(edges_to_node3) == 2
        assert workflow.get_edges_to_node("node1") == []

    def test_validate_valid_workflow(self):
        """Test validate method with valid workflow"""
        nodes = [
            Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
            Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
        ]
        edges = [Edge(id="edge1", source="node1", target="node2")]
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=nodes, edges=edges
        )
        assert workflow.validate() is True

    def test_validate_missing_id(self):
        """Test validate method with missing id"""
        nodes = [Node(id="node1", type=NodeType.AGENT, name="Agent Node")]
        workflow = WorkflowDefinition(
            id="", name="Test Workflow", nodes=nodes
        )
        assert workflow.validate() is False

    def test_validate_missing_name(self):
        """Test validate method with missing name"""
        nodes = [Node(id="node1", type=NodeType.AGENT, name="Agent Node")]
        workflow = WorkflowDefinition(
            id="workflow1", name="", nodes=nodes
        )
        assert workflow.validate() is False

    def test_validate_no_nodes(self):
        """Test validate method with no nodes"""
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=[]
        )
        assert workflow.validate() is False

    def test_validate_invalid_edge(self):
        """Test validate method with invalid edge"""
        nodes = [Node(id="node1", type=NodeType.AGENT, name="Agent Node")]
        edges = [Edge(id="edge1", source="node1", target="nonexistent")]
        workflow = WorkflowDefinition(
            id="workflow1", name="Test Workflow", nodes=nodes, edges=edges
        )
        assert workflow.validate() is False


class TestWorkflowExecution:
    """Test WorkflowExecution model"""

    def test_workflow_execution_creation(self):
        """Test creating a WorkflowExecution"""
        execution = WorkflowExecution(
            id="exec1",
            workflow_id="workflow1",
            status=WorkflowStatus.PENDING,
            current_node="node1",
            context={"key": "value"},
            error=None,
        )
        assert execution.id == "exec1"
        assert execution.workflow_id == "workflow1"
        assert execution.status == WorkflowStatus.PENDING
        assert execution.current_node == "node1"
        assert execution.context == {"key": "value"}

    def test_workflow_execution_default_values(self):
        """Test WorkflowExecution with default values"""
        execution = WorkflowExecution(
            id="exec1",
            workflow_id="workflow1",
            status=WorkflowStatus.PENDING,
        )
        assert execution.current_node is None
        assert execution.context == {}
        assert execution.error is None

    def test_workflow_execution_hash(self):
        """Test WorkflowExecution hash"""
        exec1 = WorkflowExecution(
            id="exec1", workflow_id="workflow1", status=WorkflowStatus.PENDING
        )
        exec2 = WorkflowExecution(
            id="exec1", workflow_id="workflow2", status=WorkflowStatus.COMPLETED
        )
        assert hash(exec1) == hash(exec2)

    def test_workflow_execution_equality(self):
        """Test WorkflowExecution equality"""
        exec1 = WorkflowExecution(
            id="exec1", workflow_id="workflow1", status=WorkflowStatus.PENDING
        )
        exec2 = WorkflowExecution(
            id="exec1", workflow_id="workflow2", status=WorkflowStatus.COMPLETED
        )
        exec3 = WorkflowExecution(
            id="exec2", workflow_id="workflow1", status=WorkflowStatus.PENDING
        )
        assert exec1 == exec2
        assert exec1 != exec3
