"""Workflow manager"""

from typing import Dict, Any, List
from .engine import SyncWorkflowExecutor
from .parser import WorkflowParser
from .models import WorkflowDefinition

class WorkflowManager:
    """Workflow manager class"""
    
    def __init__(self):
        """Initialize WorkflowManager"""
        self.workflows: Dict[str, WorkflowDefinition] = {}
        self.parser = WorkflowParser()
    
    def create_workflow(self, workflow_def: str) -> str:
        """Create a workflow"""
        # 解析工作流定义
        workflow = self.parser.parse_workflow(workflow_def)
        workflow_id = workflow.id
        
        self.workflows[workflow_id] = workflow
        return workflow_id
    
    def get_workflow(self, workflow_id: str) -> WorkflowDefinition:
        """Get workflow by ID"""
        return self.workflows.get(workflow_id)
    
    def list_workflows(self) -> List[WorkflowDefinition]:
        """List all workflows"""
        return list(self.workflows.values())
    
    def update_workflow(self, workflow_id: str, workflow_def: str) -> bool:
        """Update workflow"""
        if workflow_id in self.workflows:
            workflow = self.parser.parse_workflow(workflow_def)
            self.workflows[workflow_id] = workflow
            return True
        return False
    
    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete workflow"""
        if workflow_id in self.workflows:
            del self.workflows[workflow_id]
            return True
        return False
    
    def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Execute workflow"""
        if workflow_id in self.workflows:
            workflow = self.workflows[workflow_id]
            executor = SyncWorkflowExecutor(workflow)
            import asyncio
            return asyncio.run(executor.execute(workflow_id))
        raise ValueError(f"Workflow {workflow_id} not found")
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get workflow status"""
        return {"status": "completed"}