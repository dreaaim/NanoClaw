"""Test workflow checkpoint"""

import pytest
from datetime import datetime
from nanoclaw.workflow.checkpoint import (
    Checkpoint,
    CheckpointManager,
)


class TestCheckpoint:
    """Test Checkpoint model"""

    def test_checkpoint_creation(self):
        """Test creating a Checkpoint"""
        checkpoint = Checkpoint(
            id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"node1": {"status": "completed"}},
            context={"key": "value"},
        )
        assert checkpoint.id == "checkpoint1"
        assert checkpoint.workflow_id == "workflow1"
        assert checkpoint.execution_id == "exec1"
        assert checkpoint.node_states == {"node1": {"status": "completed"}}
        assert checkpoint.context == {"key": "value"}

    def test_checkpoint_default_values(self):
        """Test Checkpoint with default values"""
        checkpoint = Checkpoint(
            id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
        )
        assert checkpoint.node_states == {}
        assert checkpoint.context == {}

    def test_checkpoint_hash(self):
        """Test Checkpoint hash"""
        checkpoint1 = Checkpoint(
            id="checkpoint1", workflow_id="workflow1", execution_id="exec1"
        )
        checkpoint2 = Checkpoint(
            id="checkpoint1", workflow_id="workflow2", execution_id="exec2"
        )
        assert hash(checkpoint1) == hash(checkpoint2)

    def test_checkpoint_equality(self):
        """Test Checkpoint equality"""
        checkpoint1 = Checkpoint(
            id="checkpoint1", workflow_id="workflow1", execution_id="exec1"
        )
        checkpoint2 = Checkpoint(
            id="checkpoint1", workflow_id="workflow2", execution_id="exec2"
        )
        checkpoint3 = Checkpoint(
            id="checkpoint2", workflow_id="workflow1", execution_id="exec1"
        )
        assert checkpoint1 == checkpoint2
        assert checkpoint1 != checkpoint3


class TestCheckpointManager:
    """Test CheckpointManager"""

    def setup_method(self):
        """Set up test environment"""
        self.manager = CheckpointManager()

    def test_save_checkpoint(self):
        """Test saving a checkpoint"""
        checkpoint = self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"node1": {"status": "completed"}},
            context={"key": "value"},
        )
        assert checkpoint.id == "checkpoint1"
        assert checkpoint.workflow_id == "workflow1"

    def test_restore_checkpoint(self):
        """Test restoring a checkpoint"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"node1": {"status": "completed"}},
            context={"key": "value"},
        )
        restored = self.manager.restore("checkpoint1")
        assert restored is not None
        assert restored.id == "checkpoint1"
        assert restored.node_states == {"node1": {"status": "completed"}}

    def test_restore_nonexistent_checkpoint(self):
        """Test restoring a nonexistent checkpoint"""
        restored = self.manager.restore("nonexistent")
        assert restored is None

    def test_list_checkpoints(self):
        """Test listing all checkpoints"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec2",
            node_states={},
            context={},
        )
        checkpoints = self.manager.list()
        assert len(checkpoints) == 2

    def test_list_checkpoints_by_workflow(self):
        """Test listing checkpoints by workflow"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow2",
            execution_id="exec2",
            node_states={},
            context={},
        )
        checkpoints = self.manager.list(workflow_id="workflow1")
        assert len(checkpoints) == 1
        assert checkpoints[0].workflow_id == "workflow1"

    def test_list_checkpoints_by_execution(self):
        """Test listing checkpoints by execution"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        checkpoints = self.manager.list(execution_id="exec1")
        assert len(checkpoints) == 2

    def test_delete_checkpoint(self):
        """Test deleting a checkpoint"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        result = self.manager.delete("checkpoint1")
        assert result is True
        assert self.manager.restore("checkpoint1") is None

    def test_delete_nonexistent_checkpoint(self):
        """Test deleting a nonexistent checkpoint"""
        result = self.manager.delete("nonexistent")
        assert result is False

    def test_get_latest_checkpoint(self):
        """Test getting latest checkpoint"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"node1": {"status": "pending"}},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"node1": {"status": "completed"}},
            context={},
        )
        latest = self.manager.get_latest("exec1")
        assert latest is not None
        assert latest.id == "checkpoint2"

    def test_get_latest_nonexistent_execution(self):
        """Test getting latest checkpoint for nonexistent execution"""
        latest = self.manager.get_latest("nonexistent")
        assert latest is None

    def test_clear_all_checkpoints(self):
        """Test clearing all checkpoints"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow2",
            execution_id="exec2",
            node_states={},
            context={},
        )
        count = self.manager.clear()
        assert count == 2
        assert len(self.manager.list()) == 0

    def test_clear_checkpoints_by_execution(self):
        """Test clearing checkpoints by execution"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec2",
            node_states={},
            context={},
        )
        count = self.manager.clear(execution_id="exec1")
        assert count == 1
        assert self.manager.get_latest("exec1") is None
        assert self.manager.get_latest("exec2") is not None

    def test_checkpoint_execution_tracking(self):
        """Test checkpoint execution tracking"""
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        self.manager.save(
            checkpoint_id="checkpoint3",
            workflow_id="workflow1",
            execution_id="exec2",
            node_states={},
            context={},
        )
        checkpoints = self.manager.list(execution_id="exec1")
        assert len(checkpoints) == 2
        checkpoint_ids = [cp.id for cp in checkpoints]
        assert "checkpoint1" in checkpoint_ids
        assert "checkpoint2" in checkpoint_ids

    def test_checkpoint_sorted_by_created_at(self):
        """Test checkpoints are sorted by created_at"""
        cp1 = self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        cp2 = self.manager.save(
            checkpoint_id="checkpoint2",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context={},
        )
        checkpoints = self.manager.list(execution_id="exec1")
        assert checkpoints[0].id == "checkpoint1"
        assert checkpoints[1].id == "checkpoint2"

    def test_multiple_workflows_isolation(self):
        """Test checkpoint isolation between workflows"""
        self.manager.save(
            checkpoint_id="cp_wf1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={"data": "workflow1"},
            context={},
        )
        self.manager.save(
            checkpoint_id="cp_wf2",
            workflow_id="workflow2",
            execution_id="exec1",
            node_states={"data": "workflow2"},
            context={},
        )
        checkpoints_wf1 = self.manager.list(workflow_id="workflow1")
        checkpoints_wf2 = self.manager.list(workflow_id="workflow2")
        assert len(checkpoints_wf1) == 1
        assert len(checkpoints_wf2) == 1
        assert checkpoints_wf1[0].node_states["data"] == "workflow1"
        assert checkpoints_wf2[0].node_states["data"] == "workflow2"

    def test_checkpoint_context_preservation(self):
        """Test checkpoint context preservation"""
        context_data = {
            "user_input": "test data",
            "config": {"temperature": 0.7, "max_tokens": 1000},
            "results": [1, 2, 3],
        }
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states={},
            context=context_data,
        )
        restored = self.manager.restore("checkpoint1")
        assert restored.context == context_data
        assert restored.context["user_input"] == "test data"
        assert restored.context["config"]["temperature"] == 0.7

    def test_checkpoint_node_states_complex(self):
        """Test checkpoint with complex node states"""
        node_states = {
            "node1": {
                "status": "completed",
                "inputs": {"data": "test"},
                "outputs": {"result": "output1"},
                "execution_count": 2,
            },
            "node2": {
                "status": "running",
                "inputs": {},
                "outputs": {},
                "execution_count": 1,
            },
        }
        self.manager.save(
            checkpoint_id="checkpoint1",
            workflow_id="workflow1",
            execution_id="exec1",
            node_states=node_states,
            context={},
        )
        restored = self.manager.restore("checkpoint1")
        assert restored.node_states["node1"]["status"] == "completed"
        assert restored.node_states["node1"]["execution_count"] == 2
        assert restored.node_states["node2"]["status"] == "running"
