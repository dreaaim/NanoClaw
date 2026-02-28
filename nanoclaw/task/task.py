"""Task definition and management"""

from enum import Enum
from typing import Callable, Dict, Any, Optional
import time
import uuid

class TaskStatus(Enum):
    """Task status enum"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(Enum):
    """Task priority enum"""
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    CRITICAL = 3

class Task:
    """Task class for concurrent execution"""
    
    def __init__(self, 
                 task_id: Optional[str] = None, 
                 name: Optional[str] = None, 
                 func: Optional[Callable] = None, 
                 args: tuple = (), 
                 kwargs: Optional[Dict[str, Any]] = None, 
                 priority: TaskPriority = TaskPriority.MEDIUM,
                 agent_id: Optional[str] = None):
        """Initialize a task"""
        self.task_id = task_id or str(uuid.uuid4())
        self.name = name or f"task_{self.task_id[:8]}"
        self.func = func
        self.args = args
        self.kwargs = kwargs or {}
        self.priority = priority
        self.agent_id = agent_id
        self.status = TaskStatus.PENDING
        self.result = None
        self.error = None
        self.created_at = time.time()
        self.started_at = None
        self.completed_at = None
        self.execution_time = None
    
    def start(self):
        """Mark task as started"""
        self.status = TaskStatus.RUNNING
        self.started_at = time.time()
    
    def complete(self, result):
        """Mark task as completed"""
        self.status = TaskStatus.COMPLETED
        self.result = result
        self.completed_at = time.time()
        if self.started_at:
            self.execution_time = self.completed_at - self.started_at
    
    def fail(self, error):
        """Mark task as failed"""
        self.status = TaskStatus.FAILED
        self.error = error
        self.completed_at = time.time()
        if self.started_at:
            self.execution_time = self.completed_at - self.started_at
    
    def cancel(self):
        """Mark task as cancelled"""
        self.status = TaskStatus.CANCELLED
        self.completed_at = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary"""
        return {
            "task_id": self.task_id,
            "name": self.name,
            "status": self.status.value,
            "priority": self.priority.value,
            "agent_id": self.agent_id,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "execution_time": self.execution_time,
            "result": str(self.result) if self.result else None,
            "error": str(self.error) if self.error else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        """Create task from dictionary"""
        task = cls(
            task_id=data.get("task_id"),
            name=data.get("name"),
            priority=TaskPriority(data.get("priority", 1)),
            agent_id=data.get("agent_id")
        )
        task.status = TaskStatus(data.get("status", "pending"))
        task.created_at = data.get("created_at", time.time())
        task.started_at = data.get("started_at")
        task.completed_at = data.get("completed_at")
        task.execution_time = data.get("execution_time")
        task.result = data.get("result")
        task.error = data.get("error")
        return task