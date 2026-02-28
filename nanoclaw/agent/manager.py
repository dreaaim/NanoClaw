"""Agent manager"""

from typing import Dict, Optional, Any, Callable, List

try:
    import aagents
    HAS_A_AGENTS = True
except ImportError:
    HAS_A_AGENTS = False
    print("Warning: Microsoft Agent Framework (aagents) not installed. Using fallback implementation.")

class AgentManager:
    """Agent manager class with communication support"""
    
    def __init__(self, max_workers: int = 10):
        """Initialize AgentManager"""
        self.agents: Dict[str, 'Agent'] = {}
        self.lifecycle_manager = AgentLifecycleManager()
        from nanoclaw.agent.thread_pool import ThreadPoolConfig
        config = ThreadPoolConfig()
        config.update_config({"max_workers": max_workers})
        self.thread_pool = ThreadPoolManager(config)
        self.communication = AgentCommunication()
        self.task_scheduler = None
        self._init_task_scheduler()
    
    def _init_task_scheduler(self):
        """Initialize task scheduler"""
        try:
            from nanoclaw.task.scheduler import TaskScheduler
            self.task_scheduler = TaskScheduler(self)
            self.task_scheduler.start()
        except ImportError:
            # Task module not available
            pass
    
    def send_message(self, from_agent: str, to_agent: str, message: Dict[str, Any]) -> bool:
        """Send a message from one agent to another"""
        return self.communication.send_message(from_agent, to_agent, message)
    
    def send_protocol_message(self, message: 'AgentMessage') -> bool:
        """Send a protocol message"""
        return self.communication.send_protocol_message(message)
    
    def send_broadcast_message(self, from_agent: str, message: Dict[str, Any]) -> int:
        """Send a broadcast message to all agents"""
        return self.communication.send_broadcast_message(from_agent, message)
    
    def send_group_message(self, from_agent: str, group_name: str, message: Dict[str, Any]) -> int:
        """Send a message to all agents in a group"""
        return self.communication.send_group_message(from_agent, group_name, message)
    
    def receive_message(self, agent_id: str, block: bool = True, timeout: int = None) -> Dict[str, Any]:
        """Receive a message for an agent"""
        return self.communication.receive_message(agent_id, block, timeout)
    
    def receive_protocol_message(self, agent_id: str, block: bool = True, timeout: int = None) -> Optional['AgentMessage']:
        """Receive a protocol message"""
        return self.communication.receive_protocol_message(agent_id, block, timeout)
    
    def register_message_handler(self, agent_id: str, handler: callable):
        """Register a message handler for an agent"""
        self.communication.register_message_handler(agent_id, handler)
    
    def register_agent_group(self, group_name: str, agent_ids: List[str]):
        """Register an agent group"""
        self.communication.register_agent_group(group_name, agent_ids)
    
    def unregister_agent_group(self, group_name: str):
        """Unregister an agent group"""
        self.communication.unregister_agent_group(group_name)
    
    def get_agent_groups(self) -> Dict[str, List[str]]:
        """Get all agent groups"""
        return self.communication.get_agent_groups()
    
    def get_agents_in_group(self, group_name: str) -> List[str]:
        """Get agents in a group"""
        return self.communication.get_agents_in_group(group_name)
    
    def process_messages(self, agent_id: str):
        """Process messages for an agent"""
        self.communication.process_messages(agent_id)
    
    def create_agent(self, agent_id: str, agent_type: str, config: Optional[Dict[str, Any]] = None) -> 'Agent':
        """Create a new agent"""
        agent = Agent(agent_id, agent_type, config)
        self.agents[agent_id] = agent
        self.lifecycle_manager.set_status(agent_id, AgentStatus.CREATED)
        self.communication.register_agent(agent_id)
        if agent.memory:
            self.lifecycle_manager.register_agent_memory(agent_id, agent.memory)
            self.lifecycle_manager.memory_hooks.trigger_agent_start(agent_id, agent.memory)
        return agent
    
    def get_agent(self, agent_id: str) -> Optional['Agent']:
        """Get an agent by ID"""
        return self.agents.get(agent_id)
    
    def list_agents(self) -> Dict[str, 'Agent']:
        """List all agents"""
        return self.agents
    
    def delete_agent(self, agent_id: str) -> bool:
        """Delete an agent"""
        if agent_id in self.agents:
            agent = self.agents[agent_id]
            if agent.status == "running":
                agent.stop()
            self.communication.unregister_agent(agent_id)
            del self.agents[agent_id]
            return True
        return False
    
    def start_agent(self, agent_id: str) -> bool:
        """Start an agent"""
        agent = self.get_agent(agent_id)
        if agent:
            current_status = self.lifecycle_manager.get_status_value(agent_id)
            if current_status in ["created", "stopped"]:
                if agent.memory:
                    self.lifecycle_manager.memory_hooks.trigger_agent_start(agent_id, agent.memory)
                agent.start()
                self.lifecycle_manager.start_agent(agent_id)
                return True
            else:
                print(f"Cannot start agent {agent_id} in status: {current_status}")
        return False
    
    def stop_agent(self, agent_id: str) -> bool:
        """Stop an agent"""
        agent = self.get_agent(agent_id)
        if agent:
            current_status = self.lifecycle_manager.get_status_value(agent_id)
            if current_status in ["running", "paused"]:
                if agent.memory:
                    self.lifecycle_manager.memory_hooks.trigger_agent_stop(agent_id, agent.memory)
                agent.stop()
                self.lifecycle_manager.stop_agent(agent_id)
                return True
            else:
                print(f"Cannot stop agent {agent_id} in status: {current_status}")
        return False
    
    def pause_agent(self, agent_id: str) -> bool:
        """Pause an agent"""
        agent = self.get_agent(agent_id)
        if agent:
            current_status = self.lifecycle_manager.get_status_value(agent_id)
            if current_status == "running":
                agent.pause()
                self.lifecycle_manager.pause_agent(agent_id)
                return True
            else:
                print(f"Cannot pause agent {agent_id} in status: {current_status}")
        return False
    
    def resume_agent(self, agent_id: str) -> bool:
        """Resume an agent"""
        agent = self.get_agent(agent_id)
        if agent:
            current_status = self.lifecycle_manager.get_status_value(agent_id)
            if current_status == "paused":
                agent.resume()
                self.lifecycle_manager.resume_agent(agent_id)
                return True
            else:
                print(f"Cannot resume agent {agent_id} in status: {current_status}")
        return False
    
    def submit_task(self, agent_id: str, task: Callable, *args, **kwargs):
        """Submit a task to an agent using thread pool"""
        agent = self.get_agent(agent_id)
        if agent:
            return self.thread_pool.submit(task, *args, **kwargs)
        return None
    
    def execute_agents_concurrently(self, task: Callable, agent_ids: list = None):
        """Execute a task concurrently across multiple agents"""
        if agent_ids is None:
            agent_ids = list(self.agents.keys())
        
        futures = []
        for agent_id in agent_ids:
            future = self.submit_task(agent_id, task, agent_id)
            if future:
                futures.append(future)
        
        return futures
    
    def add_task(self, task):
        """Add a task to the scheduler"""
        if self.task_scheduler:
            return self.task_scheduler.add_task(task)
        return None
    
    def add_task_with_func(self, func, *args, **kwargs):
        """Add a task with function directly"""
        if self.task_scheduler:
            return self.task_scheduler.add_task_with_func(func, args=args, **kwargs)
        return None
    
    def get_task(self, task_id):
        """Get a task by ID"""
        if self.task_scheduler:
            return self.task_scheduler.get_task(task_id)
        return None
    
    def cancel_task(self, task_id):
        """Cancel a task"""
        if self.task_scheduler:
            return self.task_scheduler.cancel_task(task_id)
        return False
    
    def list_tasks(self, status=None):
        """List tasks by status"""
        if self.task_scheduler:
            return self.task_scheduler.list_tasks(status)
        return []
    
    def get_task_stats(self):
        """Get task statistics"""
        if self.task_scheduler:
            return self.task_scheduler.get_task_stats()
        return {}
    
    def shutdown(self):
        """Shutdown the agent manager"""
        # 停止任务调度器
        if self.task_scheduler:
            self.task_scheduler.stop()
        
        # 停止所有 agents
        for agent_id in list(self.agents.keys()):
            self.stop_agent(agent_id)
            self.delete_agent(agent_id)
        
        # 关闭线程池
        self.thread_pool.shutdown()
        
        return True

class Agent:
    """Agent class"""

    def __init__(self, agent_id: str, agent_type: str, config: Optional[Dict[str, Any]] = None):
        """Initialize Agent"""
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.config = config or {}
        self.status = "created"
        self.ms_agent = None
        self.memory: Optional[Any] = None
        self._initialize_ms_agent()
        self._initialize_memory()

    def _initialize_memory(self):
        """Initialize agent memory"""
        try:
            from nanoclaw.agent.memory import AgentMemory
            use_fallback = self.config.get("memory_fallback", False)
            short_term_limit = self.config.get("short_term_limit", 100)
            self.memory = AgentMemory(
                short_term_limit=short_term_limit,
                use_fallback=use_fallback,
            )
        except Exception as e:
            print(f"Warning: Failed to initialize memory: {e}")
            self.memory = None
    
    def _initialize_ms_agent(self):
        """Initialize Microsoft Agent Framework agent"""
        if HAS_A_AGENTS:
            try:
                # 初始化 Microsoft Agent Framework 代理
                self.ms_agent = aagents.Agent(
                    id=self.agent_id,
                    type=self.agent_type,
                    config=self.config
                )
            except Exception as e:
                print(f"Error initializing Microsoft Agent: {e}")
        else:
            # Fallback implementation when aagents is not installed
            self.ms_agent = None
            print(f"Fallback mode: Microsoft Agent Framework not available for agent {self.agent_id}")
    
    def start(self):
        """Start the agent"""
        if self.status in ["created", "stopped"]:
            if self.ms_agent:
                try:
                    self.ms_agent.start()
                    self.status = "running"
                except Exception as e:
                    print(f"Error starting agent: {e}")
                    self.status = "error"
            else:
                self.status = "running"
        else:
            print(f"Cannot start agent in status: {self.status}")
    
    def stop(self):
        """Stop the agent"""
        if self.status in ["running", "paused"]:
            if self.ms_agent:
                try:
                    self.ms_agent.stop()
                    self.status = "stopped"
                except Exception as e:
                    print(f"Error stopping agent: {e}")
            else:
                self.status = "stopped"
        else:
            print(f"Cannot stop agent in status: {self.status}")
    
    def pause(self):
        """Pause the agent"""
        if self.status == "running":
            if self.ms_agent:
                try:
                    self.ms_agent.pause()
                    self.status = "paused"
                except Exception as e:
                    print(f"Error pausing agent: {e}")
            else:
                self.status = "paused"
        else:
            print(f"Cannot pause agent in status: {self.status}")
    
    def resume(self):
        """Resume the agent"""
        if self.status == "paused":
            if self.ms_agent:
                try:
                    self.ms_agent.resume()
                    self.status = "running"
                except Exception as e:
                    print(f"Error resuming agent: {e}")
            else:
                self.status = "running"
        else:
            print(f"Cannot resume agent in status: {self.status}")

# 导入必要的类
from nanoclaw.agent.lifecycle import AgentLifecycleManager, AgentStatus
from nanoclaw.agent.thread_pool import ThreadPoolManager
from nanoclaw.agent.communication import AgentCommunication, AgentMessage