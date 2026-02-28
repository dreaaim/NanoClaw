"""Task executor for running tasks"""

from typing import Callable, Dict, Any, Optional, List
import concurrent.futures
import logging
import time
from nanoclaw.task.task import Task, TaskStatus

class TaskExecutor:
    """Task executor for running tasks"""
    
    def __init__(self, max_workers: int = 10):
        """Initialize task executor"""
        self.max_workers = max_workers
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Task executor initialized with {max_workers} workers")
    
    def execute_task(self, task: Task) -> concurrent.futures.Future:
        """Execute a single task"""
        def task_wrapper():
            try:
                task.start()
                result = task.func(*task.args, **task.kwargs)
                task.complete(result)
                self.logger.info(f"Task {task.task_id} completed successfully")
                return result
            except Exception as e:
                task.fail(e)
                self.logger.error(f"Task {task.task_id} failed: {e}")
                raise
        
        return self.executor.submit(task_wrapper)
    
    def execute_tasks(self, tasks: List[Task]) -> Dict[str, concurrent.futures.Future]:
        """Execute multiple tasks concurrently"""
        futures = {}
        for task in tasks:
            future = self.execute_task(task)
            futures[task.task_id] = future
        return futures
    
    def execute_function(self, func: Callable, *args, **kwargs) -> concurrent.futures.Future:
        """Execute a function directly"""
        return self.executor.submit(func, *args, **kwargs)
    
    def map_tasks(self, tasks: List[Task]) -> List[Any]:
        """Map tasks to executor"""
        def task_func(task):
            try:
                task.start()
                result = task.func(*task.args, **task.kwargs)
                task.complete(result)
                self.logger.info(f"Task {task.task_id} completed successfully")
                return result
            except Exception as e:
                task.fail(e)
                self.logger.error(f"Task {task.task_id} failed: {e}")
                return None
        
        return list(self.executor.map(task_func, tasks))
    
    def shutdown(self, wait: bool = True):
        """Shutdown the executor"""
        try:
            self.executor.shutdown(wait=wait)
            self.logger.info("Task executor shutdown")
        except Exception as e:
            self.logger.error(f"Error shutting down task executor: {e}")
    
    def get_running_tasks(self) -> int:
        """Get the number of running tasks"""
        # Note: ThreadPoolExecutor doesn't provide direct access to running tasks
        # This is an estimate based on max workers
        return self.max_workers
    
    def adjust_workers(self, new_max_workers: int):
        """Adjust the number of workers"""
        try:
            # Create a new executor with the new max workers
            old_executor = self.executor
            self.max_workers = new_max_workers
            self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=new_max_workers)
            
            # Shutdown the old executor
            old_executor.shutdown(wait=False)
            self.logger.info(f"Task executor adjusted to {new_max_workers} workers")
        except Exception as e:
            self.logger.error(f"Error adjusting task executor workers: {e}")
            raise