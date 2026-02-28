"""Test workflow integration functionality"""

import pytest
from nanoclaw.workflow.engine import WorkflowEngine
from nanoclaw.workflow.models import WorkflowDefinition, Node, Edge, NodeType, WorkflowStatus

class TestWorkflowIntegration:
    """Test workflow integration"""
    
    def setup_method(self):
        """Set up test environment"""
        self.workflow_engine = WorkflowEngine()
    
    def test_workflow_validation(self):
        """Test workflow validation"""
        # 测试有效工作流
        valid_workflow = {
            "nodes": [
                {"id": "1", "name": "Node 1", "type": "task"},
                {"id": "2", "name": "Node 2", "type": "task"}
            ],
            "edges": [
                {"source": "1", "target": "2"}
            ]
        }
        assert self.workflow_engine.validate_workflow(valid_workflow) is True
        
        # 测试无效工作流（缺少节点）
        invalid_workflow = {
            "edges": [
                {"source": "1", "target": "2"}
            ]
        }
        assert self.workflow_engine.validate_workflow(invalid_workflow) is False
    
    def test_workflow_execution(self):
        """Test workflow execution"""
        test_workflow = {
            "id": "test_workflow",
            "nodes": [
                {"id": "1", "name": "Node 1", "type": "task"},
                {"id": "2", "name": "Node 2", "type": "task"}
            ],
            "edges": [
                {"source": "1", "target": "2"}
            ]
        }
        result = self.workflow_engine.execute_workflow(test_workflow)
        assert result["workflow_id"] == "test_workflow"
        assert result["status"] == "completed"
        assert result["result"] == "Workflow executed successfully"
    
    def test_workflow_status(self):
        """Test getting workflow status"""
        workflow_id = "test_workflow_123"
        status = self.workflow_engine.get_workflow_status(workflow_id)
        assert status["workflow_id"] == workflow_id
        assert status["status"] == "completed"
        assert status["progress"] == 100
