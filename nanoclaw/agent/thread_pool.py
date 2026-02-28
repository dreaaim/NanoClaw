"""Thread pool management for agent execution"""

import concurrent.futures
import logging
import os
from typing import Callable, Any, Optional, Dict, List
from nanoclaw.core.config import Config

class ThreadPoolConfig:
    """Thread pool configuration"""
    
    def __init__(self):
        """Initialize thread pool configuration"""
        self.config = Config()
        self._load_config()
    
    def _load_config(self):
        """Load thread pool configuration from environment variables"""
        # Set default values if not present in config
        if "thread_pool" not in self.config.get_all():
            self.config.set("thread_pool", {
                "max_workers": int(os.getenv("THREAD_POOL_MAX_WORKERS", "10")),
                "queue_size": int(os.getenv("THREAD_POOL_QUEUE_SIZE", "1000")),
                "keep_alive_time": int(os.getenv("THREAD_POOL_KEEP_ALIVE_TIME", "60")),
                "name_prefix": os.getenv("THREAD_POOL_NAME_PREFIX", "nanoclaw-")
            })
    
    def get_max_workers(self) -> int:
        """Get maximum number of workers"""
        return self.config.get("thread_pool.max_workers", 10)
    
    def get_queue_size(self) -> int:
        """Get queue size"""
        return self.config.get("thread_pool.queue_size", 1000)
    
    def get_keep_alive_time(self) -> int:
        """Get keep alive time in seconds"""
        return self.config.get("thread_pool.keep_alive_time", 60)
    
    def get_name_prefix(self) -> str:
        """Get thread name prefix"""
        return self.config.get("thread_pool.name_prefix", "nanoclaw-")
    
    def update_config(self, config: Dict[str, Any]):
        """Update thread pool configuration"""
        for key, value in config.items():
            self.config.set(f"thread_pool.{key}", value)

class ThreadPoolManager:
    """Thread pool manager for agent execution"""
    
    def __init__(self, config: Optional[ThreadPoolConfig] = None):
        """Initialize ThreadPoolManager"""
        self.thread_pool_config = config or ThreadPoolConfig()
        self.max_workers = self.thread_pool_config.get_max_workers()
        self.queue_size = self.thread_pool_config.get_queue_size()
        self.keep_alive_time = self.thread_pool_config.get_keep_alive_time()
        self.name_prefix = self.thread_pool_config.get_name_prefix()
        
        # Create thread pool executor
        self.executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix=self.name_prefix
        )
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Thread pool initialized with {self.max_workers} workers")
        self.logger.info(f"Thread pool configuration: queue_size={self.queue_size}, keep_alive_time={self.keep_alive_time}, name_prefix={self.name_prefix}")
    
    def submit(self, func: Callable, *args, **kwargs) -> concurrent.futures.Future:
        """Submit a task to the thread pool"""
        try:
            future = self.executor.submit(func, *args, **kwargs)
            self.logger.debug(f"Task submitted to thread pool: {func.__name__}")
            return future
        except Exception as e:
            self.logger.error(f"Error submitting task to thread pool: {str(e)}")
            raise
    
    def map(self, func: Callable, *iterables, timeout: Optional[float] = None) -> list:
        """Map a function over multiple arguments"""
        try:
            results = list(self.executor.map(func, *iterables, timeout=timeout))
            self.logger.debug(f"Map operation completed: {func.__name__}")
            return results
        except Exception as e:
            self.logger.error(f"Error in map operation: {str(e)}")
            raise
    
    def shutdown(self, wait: bool = True):
        """Shutdown the thread pool"""
        try:
            self.executor.shutdown(wait=wait)
            self.logger.info("Thread pool shutdown")
        except Exception as e:
            self.logger.error(f"Error shutting down thread pool: {str(e)}")
    
    def get_running_tasks(self) -> int:
        """Get the number of running tasks"""
        # Note: ThreadPoolExecutor doesn't provide direct access to running tasks
        # This is an estimate based on max workers
        return self.max_workers
    
    def adjust_workers(self, new_max_workers: int):
        """Adjust the number of workers in the thread pool"""
        try:
            # Create a new executor with the new max workers
            old_executor = self.executor
            self.max_workers = new_max_workers
            self.executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=new_max_workers,
                thread_name_prefix=self.name_prefix
            )
            
            # Shutdown the old executor
            old_executor.shutdown(wait=False)
            self.logger.info(f"Thread pool adjusted to {new_max_workers} workers")
        except Exception as e:
            self.logger.error(f"Error adjusting thread pool workers: {str(e)}")
            raise
    
    def get_config(self) -> ThreadPoolConfig:
        """Get thread pool configuration"""
        return self.thread_pool_config
    
    def update_config(self, config: Dict[str, Any]):
        """Update thread pool configuration"""
        self.thread_pool_config.update_config(config)
        
        # Update max workers if changed
        new_max_workers = self.thread_pool_config.get_max_workers()
        if new_max_workers != self.max_workers:
            self.adjust_workers(new_max_workers)
        
        # Update other config values
        self.queue_size = self.thread_pool_config.get_queue_size()
        self.keep_alive_time = self.thread_pool_config.get_keep_alive_time()
        self.name_prefix = self.thread_pool_config.get_name_prefix()
        
        self.logger.info(f"Thread pool configuration updated: max_workers={self.max_workers}, queue_size={self.queue_size}, keep_alive_time={self.keep_alive_time}, name_prefix={self.name_prefix}")

class ThreadPoolFactory:
    """Thread pool factory for creating thread pools"""
    
    _thread_pools: Dict[str, ThreadPoolManager] = {}
    
    @classmethod
    def create_thread_pool(cls, name: str, config: Optional[ThreadPoolConfig] = None) -> ThreadPoolManager:
        """Create a thread pool with the given name"""
        if name not in cls._thread_pools:
            cls._thread_pools[name] = ThreadPoolManager(config)
            logging.getLogger(__name__).info(f"Created thread pool: {name}")
        return cls._thread_pools[name]
    
    @classmethod
    def get_thread_pool(cls, name: str) -> Optional[ThreadPoolManager]:
        """Get an existing thread pool by name"""
        return cls._thread_pools.get(name)
    
    @classmethod
    def shutdown_all(cls):
        """Shutdown all thread pools"""
        for name, pool in cls._thread_pools.items():
            pool.shutdown()
            logging.getLogger(__name__).info(f"Shutdown thread pool: {name}")
        cls._thread_pools.clear()
    
    @classmethod
    def list_thread_pools(cls) -> List[str]:
        """List all thread pools"""
        return list(cls._thread_pools.keys())