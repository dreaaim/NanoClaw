"""Agent lifecycle management"""

from enum import Enum
from typing import Dict, Any, Optional, Callable, List
import time
import logging

class AgentStatus(Enum):
    """Agent status enum"""
    CREATED = "created"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


class MemoryHooks:
    """Memory hooks for agent lifecycle"""

    def __init__(self):
        self.on_session_start: List[Callable] = []
        self.on_session_end: List[Callable] = []
        self.on_agent_start: List[Callable] = []
        self.on_agent_stop: List[Callable] = []

    def register_session_start(self, callback: Callable):
        """Register session start callback"""
        self.on_session_start.append(callback)

    def register_session_end(self, callback: Callable):
        """Register session end callback"""
        self.on_session_end.append(callback)

    def register_agent_start(self, callback: Callable):
        """Register agent start callback"""
        self.on_agent_start.append(callback)

    def register_agent_stop(self, callback: Callable):
        """Register agent stop callback"""
        self.on_agent_stop.append(callback)

    def trigger_session_start(self, agent_id: str, memory: Any):
        """Trigger session start hooks"""
        for callback in self.on_session_start:
            try:
                callback(agent_id, memory)
            except Exception as e:
                logging.getLogger(__name__).error(f"Session start hook error: {e}")

    def trigger_session_end(self, agent_id: str, memory: Any):
        """Trigger session end hooks"""
        for callback in self.on_session_end:
            try:
                callback(agent_id, memory)
            except Exception as e:
                logging.getLogger(__name__).error(f"Session end hook error: {e}")

    def trigger_agent_start(self, agent_id: str, memory: Any):
        """Trigger agent start hooks"""
        for callback in self.on_agent_start:
            try:
                callback(agent_id, memory)
            except Exception as e:
                logging.getLogger(__name__).error(f"Agent start hook error: {e}")

    def trigger_agent_stop(self, agent_id: str, memory: Any):
        """Trigger agent stop hooks"""
        for callback in self.on_agent_stop:
            try:
                callback(agent_id, memory)
            except Exception as e:
                logging.getLogger(__name__).error(f"Agent stop hook error: {e}")

class AgentLifecycleManager:
    """Agent lifecycle manager"""

    def __init__(self):
        """Initialize AgentLifecycleManager"""
        self.agent_statuses: Dict[str, AgentStatus] = {}
        self.agent_errors: Dict[str, str] = {}
        self.agent_metadata: Dict[str, Dict[str, Any]] = {}
        self.agent_memories: Dict[str, Any] = {}
        self.memory_hooks = MemoryHooks()
        self.logger = logging.getLogger(__name__)

    def register_agent_memory(self, agent_id: str, memory: Any):
        """Register agent memory for lifecycle management"""
        self.agent_memories[agent_id] = memory
    
    def set_status(self, agent_id: str, status: AgentStatus):
        """Set agent status"""
        old_status = self.get_status(agent_id)
        if self._validate_status_transition(old_status, status) or (old_status == status and agent_id not in self.agent_statuses):
            self.agent_statuses[agent_id] = status
            if old_status != status:
                self.logger.info(f"Agent {agent_id} status changed from {old_status.value} to {status.value}")
            # 更新元数据
            if agent_id not in self.agent_metadata:
                self.agent_metadata[agent_id] = {}
            self.agent_metadata[agent_id]['last_status_change'] = time.time()
            self.agent_metadata[agent_id]['current_status'] = status.value
        else:
            self.logger.error(f"Invalid status transition for agent {agent_id}: {old_status.value} -> {status.value}")
    
    def get_status(self, agent_id: str) -> AgentStatus:
        """Get agent status"""
        return self.agent_statuses.get(agent_id, AgentStatus.CREATED)
    
    def get_status_value(self, agent_id: str) -> str:
        """Get agent status as string"""
        return self.get_status(agent_id).value
    
    def get_error(self, agent_id: str) -> Optional[str]:
        """Get agent error message"""
        return self.agent_errors.get(agent_id)
    
    def get_metadata(self, agent_id: str) -> Dict[str, Any]:
        """Get agent metadata"""
        return self.agent_metadata.get(agent_id, {})
    
    def start_agent(self, agent_id: str):
        """Start agent"""
        try:
            self.set_status(agent_id, AgentStatus.STARTING)
            # 执行启动逻辑
            # 这里可以添加实际的启动逻辑，如初始化资源、连接服务等
            time.sleep(0.1)  # 模拟启动时间
            self.set_status(agent_id, AgentStatus.RUNNING)
        except Exception as e:
            error_msg = f"Failed to start agent: {str(e)}"
            self.logger.error(error_msg)
            self.set_error(agent_id, error_msg)
            self.set_status(agent_id, AgentStatus.ERROR)
    
    def stop_agent(self, agent_id: str):
        """Stop agent"""
        try:
            self.set_status(agent_id, AgentStatus.STOPPING)
            # 执行停止逻辑
            # 这里可以添加实际的停止逻辑，如释放资源、断开连接等
            time.sleep(0.1)  # 模拟停止时间
            self.set_status(agent_id, AgentStatus.STOPPED)
        except Exception as e:
            error_msg = f"Failed to stop agent: {str(e)}"
            self.logger.error(error_msg)
            self.set_error(agent_id, error_msg)
            self.set_status(agent_id, AgentStatus.ERROR)
    
    def pause_agent(self, agent_id: str):
        """Pause agent"""
        try:
            current_status = self.get_status(agent_id)
            if current_status == AgentStatus.RUNNING:
                self.set_status(agent_id, AgentStatus.PAUSED)
            else:
                self.logger.warning(f"Cannot pause agent {agent_id} in status {current_status.value}")
        except Exception as e:
            error_msg = f"Failed to pause agent: {str(e)}"
            self.logger.error(error_msg)
            self.set_error(agent_id, error_msg)
            self.set_status(agent_id, AgentStatus.ERROR)
    
    def resume_agent(self, agent_id: str):
        """Resume agent"""
        try:
            current_status = self.get_status(agent_id)
            if current_status == AgentStatus.PAUSED:
                self.set_status(agent_id, AgentStatus.RUNNING)
            else:
                self.logger.warning(f"Cannot resume agent {agent_id} in status {current_status.value}")
        except Exception as e:
            error_msg = f"Failed to resume agent: {str(e)}"
            self.logger.error(error_msg)
            self.set_error(agent_id, error_msg)
            self.set_status(agent_id, AgentStatus.ERROR)
    
    def set_error(self, agent_id: str, error: str):
        """Set agent error status"""
        self.agent_errors[agent_id] = error
        self.set_status(agent_id, AgentStatus.ERROR)
    
    def reset_agent(self, agent_id: str):
        """Reset agent to created status"""
        self.set_status(agent_id, AgentStatus.CREATED)
        if agent_id in self.agent_errors:
            del self.agent_errors[agent_id]
    
    def _validate_status_transition(self, from_status: AgentStatus, to_status: AgentStatus) -> bool:
        """Validate status transition"""
        valid_transitions = {
            AgentStatus.CREATED: [AgentStatus.STARTING, AgentStatus.ERROR],
            AgentStatus.STARTING: [AgentStatus.RUNNING, AgentStatus.ERROR, AgentStatus.STOPPING],
            AgentStatus.RUNNING: [AgentStatus.PAUSED, AgentStatus.STOPPING, AgentStatus.ERROR],
            AgentStatus.PAUSED: [AgentStatus.RUNNING, AgentStatus.STOPPING, AgentStatus.ERROR],
            AgentStatus.STOPPING: [AgentStatus.STOPPED, AgentStatus.ERROR],
            AgentStatus.STOPPED: [AgentStatus.STARTING, AgentStatus.ERROR],
            AgentStatus.ERROR: [AgentStatus.STARTING, AgentStatus.STOPPING, AgentStatus.CREATED]
        }
        return to_status in valid_transitions.get(from_status, [])