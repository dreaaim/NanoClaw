"""Task scheduler for managing and dispatching tasks"""

from typing import Dict, List, Optional, Callable
import heapq
import threading
import time
import logging
from nanoclaw.task.task import Task, TaskStatus, TaskPriority
from nanoclaw.agent.manager import AgentManager

class TaskScheduler:
    """Task scheduler for managing and dispatching tasks"""
    
    def __init__(self, agent_manager: AgentManager):
        """Initialize task scheduler"""
        self.agent_manager = agent_manager
        self.task_queue = []  # Priority queue for tasks
        self.running_tasks: Dict[str, Task] = {}
        self.completed_tasks: Dict[str, Task] = {}
        self.lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        self.running = False
        self.worker_thread = None
    
    def start(self):
        """Start the task scheduler"""
        if not self.running:
            self.running = True
            self.worker_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.worker_thread.start()
            self.logger.info("Task scheduler started")
    
    def stop(self):
        """Stop the task scheduler"""
        if self.running:
            self.running = False
            if self.worker_thread:
                self.worker_thread.join(timeout=5)
            self.logger.info("Task scheduler stopped")
    
    def add_task(self, task: Task) -> str:
        """Add a task to the scheduler"""
        with self.lock:
            # Add task to priority queue (negative priority for max-heap behavior)
            heapq.heappush(self.task_queue, (-task.priority.value, time.time(), task))
            self.logger.info(f"Task added: {task.task_id} - {task.name}")
            return task.task_id
    
    def add_task_with_func(self, 
                          func: Callable, 
                          args: tuple = (), 
                          kwargs: Optional[Dict] = None, 
                          name: Optional[str] = None, 
                          priority: TaskPriority = TaskPriority.MEDIUM,
                          agent_id: Optional[str] = None) -> str:
        """Add a task with function directly"""
        task = Task(
            name=name,
            func=func,
            args=args,
            kwargs=kwargs,
            priority=priority,
            agent_id=agent_id
        )
        return self.add_task(task)
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID"""
        with self.lock:
            # Check running tasks
            if task_id in self.running_tasks:
                return self.running_tasks[task_id]
            # Check completed tasks
            if task_id in self.completed_tasks:
                return self.completed_tasks[task_id]
            # Check task queue
            for _, _, task in self.task_queue:
                if task.task_id == task_id:
                    return task
            return None
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a task"""
        with self.lock:
            # Check if task is in queue
            new_queue = []
            task_found = False
            for item in self.task_queue:
                if item[2].task_id == task_id:
                    item[2].cancel()
                    self.completed_tasks[task_id] = item[2]
                    task_found = True
                    self.logger.info(f"Task cancelled: {task_id}")
                else:
                    new_queue.append(item)
            
            if task_found:
                self.task_queue = new_queue
                heapq.heapify(self.task_queue)
                return True
            
            # Check if task is running
            if task_id in self.running_tasks:
                # Note: Cannot cancel running tasks in this implementation
                self.logger.warning(f"Cannot cancel running task: {task_id}")
                return False
            
            return False
    
    def list_tasks(self, status: Optional[TaskStatus] = None) -> List[Task]:
        """List tasks by status"""
        tasks = []
        with self.lock:
            if status is None:
                # All tasks
                for _, _, task in self.task_queue:
                    tasks.append(task)
                tasks.extend(self.running_tasks.values())
                tasks.extend(self.completed_tasks.values())
            else:
                # Filter by status
                if status == TaskStatus.PENDING:
                    for _, _, task in self.task_queue:
                        tasks.append(task)
                elif status == TaskStatus.RUNNING:
                    tasks.extend(self.running_tasks.values())
                else:
                    for task in self.completed_tasks.values():
                        if task.status == status:
                            tasks.append(task)
        return tasks
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                self._process_tasks()
                time.sleep(0.1)  # Small delay to avoid busy waiting
            except Exception as e:
                self.logger.error(f"Scheduler loop error: {e}")
                time.sleep(1)  # Longer delay on error
    
    def _process_tasks(self):
        """Process tasks in the queue"""
        with self.lock:
            # Get available agents
            available_agents = self._get_available_agents()
            
            # Process tasks if agents are available
            while available_agents and self.task_queue:
                # Get next task (highest priority first)
                _, _, task = heapq.heappop(self.task_queue)
                
                # Assign to specific agent if specified
                target_agent = task.agent_id
                if target_agent and target_agent in available_agents:
                    agent_id = target_agent
                else:
                    # Select first available agent
                    agent_id = next(iter(available_agents))
                
                # Assign task to agent
                if self._assign_task_to_agent(task, agent_id):
                    self.running_tasks[task.task_id] = task
                    available_agents.remove(agent_id)
                    self.logger.info(f"Task {task.task_id} assigned to agent {agent_id}")
                else:
                    # If assignment fails, put task back in queue
                    heapq.heappush(self.task_queue, (-task.priority.value, time.time(), task))
                    break
    
    def _get_available_agents(self) -> List[str]:
        """Get list of available agents"""
        available = []
        for agent_id, agent in self.agent_manager.agents.items():
            if agent.status == "running":
                available.append(agent_id)
        return available
    
    def _assign_task_to_agent(self, task: Task, agent_id: str) -> bool:
        """Assign a task to an agent"""
        try:
            # Submit task to agent's thread pool
            def task_wrapper():
                try:
                    task.start()
                    result = task.func(*task.args, **task.kwargs)
                    task.complete(result)
                    with self.lock:
                        if task.task_id in self.running_tasks:
                            del self.running_tasks[task.task_id]
                        self.completed_tasks[task.task_id] = task
                    self.logger.info(f"Task {task.task_id} completed successfully")
                except Exception as e:
                    task.fail(e)
                    with self.lock:
                        if task.task_id in self.running_tasks:
                            del self.running_tasks[task.task_id]
                        self.completed_tasks[task.task_id] = task
                    self.logger.error(f"Task {task.task_id} failed: {e}")
            
            # Submit the task
            future = self.agent_manager.submit_task(agent_id, task_wrapper)
            return future is not None
        except Exception as e:
            self.logger.error(f"Failed to assign task {task.task_id} to agent {agent_id}: {e}")
            return False
    
    def get_task_stats(self) -> Dict[str, int]:
        """Get task statistics"""
        with self.lock:
            stats = {
                "pending": len(self.task_queue),
                "running": len(self.running_tasks),
                "completed": 0,
                "failed": 0,
                "cancelled": 0
            }
            
            for task in self.completed_tasks.values():
                if task.status == TaskStatus.COMPLETED:
                    stats["completed"] += 1
                elif task.status == TaskStatus.FAILED:
                    stats["failed"] += 1
                elif task.status == TaskStatus.CANCELLED:
                    stats["cancelled"] += 1
            
            return stats