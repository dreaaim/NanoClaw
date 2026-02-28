"""Test workflow engine"""

import asyncio
import pytest
from nanoclaw.workflow.models import (
    Edge,
    Node,
    NodeType,
    WorkflowDefinition,
    WorkflowStatus,
)
from nanoclaw.workflow.engine import (
    WorkflowContext,
    WorkflowExecutor,
    SyncWorkflowExecutor,
    AsyncWorkflowExecutor,
    WorkflowStateManager,
    NodeState,
    NodeMessage,
)
from nanoclaw.workflow.events import WorkflowEventListener


class TestNodeMessage:
    """Test NodeMessage model"""

    def test_node_message_creation(self):
        """Test creating a NodeMessage"""
        message = NodeMessage(
            id="msg1",
            source_node_id="node1",
            target_node_id="node2",
            payload={"key": "value"},
        )
        assert message.id == "msg1"
        assert message.source_node_id == "node1"
        assert message.target_node_id == "node2"
        assert message.payload == {"key": "value"}

    def test_node_message_default_id(self):
        """Test NodeMessage with default ID"""
        message = NodeMessage(
            source_node_id="node1",
            target_node_id="node2",
            payload={"key": "value"},
        )
        assert message.id is not None


class TestNodeState:
    """Test NodeState model"""

    def test_node_state_creation(self):
        """Test creating a NodeState"""
        state = NodeState(
            node_id="node1",
            status=WorkflowStatus.PENDING,
            inputs={"input1": "data"},
            outputs={"output1": "result"},
        )
        assert state.node_id == "node1"
        assert state.status == WorkflowStatus.PENDING
        assert state.inputs == {"input1": "data"}
        assert state.outputs == {"output1": "result"}

    def test_node_state_default_values(self):
        """Test NodeState with default values"""
        state = NodeState(node_id="node1")
        assert state.status == WorkflowStatus.PENDING
        assert state.inputs == {}
        assert state.outputs == {}
        assert state.error is None
        assert state.execution_count == 0


class TestWorkflowContext:
    """Test WorkflowContext"""

    def setup_method(self):
        """Set up test environment"""
        self.context = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
            initial_data={"key": "value"},
        )

    def test_context_creation(self):
        """Test creating a WorkflowContext"""
        assert self.context.workflow_id == "workflow1"
        assert self.context.execution_id == "exec1"
        assert self.context.data == {"key": "value"}

    def test_get_data(self):
        """Test getting data from context"""
        assert self.context.get_data("key") == "value"
        assert self.context.get_data("nonexistent", "default") == "default"

    def test_set_data(self):
        """Test setting data in context"""
        self.context.set_data("new_key", "new_value")
        assert self.context.get_data("new_key") == "new_value"

    def test_get_node_state(self):
        """Test getting node state"""
        state = self.context.get_node_state("node1")
        assert state.node_id == "node1"
        assert state.status == WorkflowStatus.PENDING

    def test_set_node_state(self):
        """Test setting node state"""
        state = NodeState(
            node_id="node1",
            status=WorkflowStatus.COMPLETED,
            outputs={"result": "done"},
        )
        self.context.set_node_state("node1", state)
        retrieved = self.context.get_node_state("node1")
        assert retrieved.status == WorkflowStatus.COMPLETED

    def test_get_output(self):
        """Test getting node output"""
        state = NodeState(
            node_id="node1",
            outputs={"result": "done"},
        )
        self.context.set_node_state("node1", state)
        assert self.context.get_output("node1", "result") == "done"

    def test_set_output(self):
        """Test setting node output"""
        self.context.set_output("node1", "result", "done")
        assert self.context.get_output("node1", "result") == "done"

    def test_send_message(self):
        """Test sending a message"""
        message = self.context.send_message(
            source_node_id="node1",
            target_node_id="node2",
            payload={"data": "test"},
        )
        assert message.source_node_id == "node1"
        assert message.target_node_id == "node2"
        assert self.context.has_messages()

    def test_get_pending_messages(self):
        """Test getting pending messages"""
        self.context.send_message("node1", "node2", {"data": "test1"})
        self.context.send_message("node1", "node3", {"data": "test2"})
        messages = self.context.get_pending_messages()
        assert len(messages) == 2

    def test_get_pending_messages_for_node(self):
        """Test getting pending messages for specific node"""
        self.context.send_message("node1", "node2", {"data": "test1"})
        self.context.send_message("node1", "node3", {"data": "test2"})
        messages = self.context.get_pending_messages("node2")
        assert len(messages) == 1
        assert messages[0].target_node_id == "node2"

    def test_clear_messages(self):
        """Test clearing messages"""
        self.context.send_message("node1", "node2", {"data": "test"})
        self.context.clear_messages()
        assert not self.context.has_messages()

    def test_message_listener(self):
        """Test message listener"""
        received = []

        def listener(msg):
            received.append(msg)

        self.context.add_message_listener(listener)
        self.context.send_message("node1", "node2", {"data": "test"})
        assert len(received) == 1


class TestSyncWorkflowExecutor:
    """Test SyncWorkflowExecutor"""

    def setup_method(self):
        """Set up test environment"""
        self.workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            ],
            edges=[Edge(id="edge1", source="node1", target="node2")],
        )
        self.executor = SyncWorkflowExecutor(self.workflow)

    @pytest.mark.asyncio
    async def test_execute_simple_workflow(self):
        """Test executing a simple workflow"""
        result = await self.executor.execute("exec1", {"input": "data"})
        assert "input" in result

    @pytest.mark.asyncio
    async def test_execute_with_custom_node_executor(self):
        """Test executing with custom node executor"""
        context_holder = {}

        async def custom_executor(context, node):
            context_holder["context"] = context
            context.set_output(node.id, "result", f"executed {node.id}")
            return {"result": f"executed {node.id}"}

        self.executor.register_node_executor(NodeType.AGENT, custom_executor)
        result = await self.executor.execute("exec1")
        node1_state = context_holder["context"].get_node_state("node1")
        assert node1_state.outputs.get("result") == "executed node1"

    @pytest.mark.asyncio
    async def test_execute_no_start_node(self):
        """Test executing workflow with no start node"""
        empty_workflow = WorkflowDefinition(
            id="workflow2",
            name="Empty Workflow",
            nodes=[],
        )
        executor = SyncWorkflowExecutor(empty_workflow)
        with pytest.raises(ValueError, match="No start node"):
            await executor.execute("exec1")


class TestAsyncWorkflowExecutor:
    """Test AsyncWorkflowExecutor"""

    def setup_method(self):
        """Set up test environment"""
        self.workflow = WorkflowDefinition(
            id="workflow1",
            name="Test Workflow",
            nodes=[
                Node(id="node1", type=NodeType.AGENT, name="Agent Node"),
                Node(id="node2", type=NodeType.LOGIC, name="Logic Node"),
            ],
            edges=[Edge(id="edge1", source="node1", target="node2")],
        )
        self.executor = AsyncWorkflowExecutor(self.workflow)

    @pytest.mark.asyncio
    async def test_execute_simple_workflow(self):
        """Test executing a simple workflow"""
        result = await self.executor.execute("exec1", {"input": "data"})
        assert "input" in result

    @pytest.mark.asyncio
    async def test_pause_and_resume(self):
        """Test pausing and resuming execution"""
        self.executor._running_executions["exec1"] = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
        )
        paused = await self.executor.pause("exec1")
        assert paused is True
        assert "exec1" in self.executor._paused_executions

        resumed = await self.executor.resume("exec1")
        assert resumed is True
        assert "exec1" in self.executor._running_executions

    @pytest.mark.asyncio
    async def test_pause_nonexistent_execution(self):
        """Test pausing nonexistent execution"""
        result = await self.executor.pause("nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_resume_nonexistent_execution(self):
        """Test resuming nonexistent execution"""
        result = await self.executor.resume("nonexistent")
        assert result is False


class TestWorkflowStateManager:
    """Test WorkflowStateManager"""

    def setup_method(self):
        """Set up test environment"""
        self.state_manager = WorkflowStateManager()

    def test_set_and_get_state(self):
        """Test setting and getting state"""
        self.state_manager.set_state("exec1", WorkflowStatus.RUNNING)
        assert self.state_manager.get_state("exec1") == WorkflowStatus.RUNNING

    def test_get_nonexistent_state(self):
        """Test getting nonexistent state"""
        assert self.state_manager.get_state("nonexistent") is None

    def test_create_checkpoint(self):
        """Test creating checkpoint"""
        context = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
            initial_data={"key": "value"},
        )
        checkpoint_id = self.state_manager.create_checkpoint(
            workflow_id="workflow1",
            execution_id="exec1",
            context=context,
        )
        assert checkpoint_id is not None
        assert self.state_manager.get_latest_checkpoint("exec1") == checkpoint_id

    def test_restore_checkpoint(self):
        """Test restoring checkpoint"""
        context = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
            initial_data={"key": "value"},
        )
        node_state = NodeState(
            node_id="node1",
            status=WorkflowStatus.COMPLETED,
            outputs={"result": "done"},
        )
        context.set_node_state("node1", node_state)

        checkpoint_id = self.state_manager.create_checkpoint(
            workflow_id="workflow1",
            execution_id="exec1",
            context=context,
        )

        restored = self.state_manager.restore_checkpoint(checkpoint_id)
        assert restored is not None
        restored_context, restored_states = restored
        assert "key" in restored_context

    def test_remove_checkpoint(self):
        """Test removing checkpoint"""
        context = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
        )
        checkpoint_id = self.state_manager.create_checkpoint(
            workflow_id="workflow1",
            execution_id="exec1",
            context=context,
        )
        result = self.state_manager.remove_checkpoint(checkpoint_id, "exec1")
        assert result is True
        assert self.state_manager.get_latest_checkpoint("exec1") is None

    def test_clear_state(self):
        """Test clearing state"""
        self.state_manager.set_state("exec1", WorkflowStatus.RUNNING)
        context = WorkflowContext(
            workflow_id="workflow1",
            execution_id="exec1",
        )
        self.state_manager.create_checkpoint(
            workflow_id="workflow1",
            execution_id="exec1",
            context=context,
        )

        self.state_manager.clear("exec1")
        assert self.state_manager.get_state("exec1") is None
        assert self.state_manager.get_latest_checkpoint("exec1") is None


class TestWorkflowEngine:
    """Test WorkflowEngine"""

    def setup_method(self):
        """Set up test environment"""
        from nanoclaw.workflow.engine import WorkflowEngine
        self.engine = WorkflowEngine()

    def test_execute_workflow(self):
        """Test executing a workflow"""
        result = self.engine.execute_workflow({"id": "workflow1", "nodes": [], "edges": []})
        assert result["status"] == "completed"

    def test_validate_workflow(self):
        """Test validating a workflow"""
        valid = self.engine.validate_workflow({"nodes": [], "edges": []})
        assert valid is True
        invalid = self.engine.validate_workflow({"invalid": "structure"})
        assert invalid is False

    def test_get_workflow_status(self):
        """Test getting workflow status"""
        status = self.engine.get_workflow_status("workflow1")
        assert "workflow_id" in status
        assert "status" in status
