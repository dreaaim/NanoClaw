"""Agent communication with protocol support"""

from typing import Dict, Any, Optional, List
import queue
import json
import uuid
import time
from enum import Enum

class MessageType(Enum):
    """Message type enum"""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"

class AgentMessage:
    """Agent message class"""
    
    def __init__(self, message_type: MessageType, from_agent: str, to_agent: str, 
                 body: Dict[str, Any], correlation_id: Optional[str] = None):
        """Initialize AgentMessage"""
        self.message_id = str(uuid.uuid4())
        self.type = message_type.value
        self.from_agent = from_agent
        self.to_agent = to_agent
        self.timestamp = time.time()
        self.correlation_id = correlation_id
        self.body = body
        self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary"""
        return {
            "message_id": self.message_id,
            "type": self.type,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
            "body": self.body,
            "metadata": self.metadata
        }
    
    def to_json(self) -> str:
        """Convert message to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentMessage':
        """Create message from dictionary"""
        message = cls(
            MessageType(data.get("type")),
            data.get("from_agent"),
            data.get("to_agent"),
            data.get("body", {}),
            data.get("correlation_id")
        )
        message.message_id = data.get("message_id", message.message_id)
        message.timestamp = data.get("timestamp", message.timestamp)
        message.metadata = data.get("metadata", {})
        return message
    
    @classmethod
    def from_json(cls, json_str: str) -> 'AgentMessage':
        """Create message from JSON string"""
        data = json.loads(json_str)
        return cls.from_dict(data)

class AgentCommunication:
    """Agent communication class with protocol support"""
    
    def __init__(self):
        """Initialize AgentCommunication"""
        self.message_queues: Dict[str, queue.Queue] = {}
        self.message_handlers: Dict[str, callable] = {}
        self.agent_groups: Dict[str, List[str]] = {}
        self.max_retries = 3
    
    def register_agent(self, agent_id: str):
        """Register an agent for communication"""
        self.message_queues[agent_id] = queue.Queue()
    
    def register_agent_group(self, group_name: str, agent_ids: List[str]):
        """Register an agent group"""
        self.agent_groups[group_name] = agent_ids
    
    def send_message(self, from_agent: str, to_agent: str, message: Dict[str, Any], retry_count: int = 0) -> bool:
        """Send a message from one agent to another with retry"""
        try:
            if to_agent in self.message_queues:
                self.message_queues[to_agent].put({
                    "from": from_agent,
                    "message": message
                })
                return True
            else:
                if retry_count < self.max_retries:
                    import time
                    time.sleep(0.1)
                    return self.send_message(from_agent, to_agent, message, retry_count + 1)
                return False
        except Exception as e:
            print(f"Error sending message: {e}")
            return False
    
    def send_protocol_message(self, message: AgentMessage) -> bool:
        """Send a protocol message"""
        return self.send_message(
            message.from_agent,
            message.to_agent,
            message.to_dict()
        )
    
    def send_broadcast_message(self, from_agent: str, message: Dict[str, Any]) -> int:
        """Send a broadcast message to all agents"""
        sent_count = 0
        for agent_id in self.message_queues:
            if agent_id != from_agent:
                if self.send_message(from_agent, agent_id, message):
                    sent_count += 1
        return sent_count
    
    def send_group_message(self, from_agent: str, group_name: str, message: Dict[str, Any]) -> int:
        """Send a message to all agents in a group"""
        if group_name not in self.agent_groups:
            return 0
        
        sent_count = 0
        for agent_id in self.agent_groups[group_name]:
            if agent_id != from_agent:
                if self.send_message(from_agent, agent_id, message):
                    sent_count += 1
        return sent_count
    
    def receive_message(self, agent_id: str, block: bool = True, timeout: int = None) -> Dict[str, Any]:
        """Receive a message for an agent"""
        if agent_id in self.message_queues:
            try:
                return self.message_queues[agent_id].get(block=block, timeout=timeout)
            except queue.Empty:
                return None
        return None
    
    def receive_protocol_message(self, agent_id: str, block: bool = True, timeout: int = None) -> Optional[AgentMessage]:
        """Receive a protocol message"""
        raw_message = self.receive_message(agent_id, block, timeout)
        if raw_message and "message" in raw_message:
            try:
                return AgentMessage.from_dict(raw_message["message"])
            except Exception as e:
                print(f"Error parsing protocol message: {e}")
                return None
        return None
    
    def register_message_handler(self, agent_id: str, handler: callable):
        """Register a message handler for an agent"""
        self.message_handlers[agent_id] = handler
    
    def process_messages(self, agent_id: str):
        """Process messages for an agent"""
        if agent_id in self.message_handlers:
            while True:
                message = self.receive_protocol_message(agent_id, block=False)
                if message:
                    try:
                        self.message_handlers[agent_id](message)
                    except Exception as e:
                        print(f"Error processing message: {e}")
                else:
                    break
    
    def unregister_agent(self, agent_id: str):
        """Unregister an agent"""
        if agent_id in self.message_queues:
            del self.message_queues[agent_id]
        if agent_id in self.message_handlers:
            del self.message_handlers[agent_id]
        # 从所有组中移除该 agent
        for group_name, agents in self.agent_groups.items():
            if agent_id in agents:
                agents.remove(agent_id)
    
    def unregister_agent_group(self, group_name: str):
        """Unregister an agent group"""
        if group_name in self.agent_groups:
            del self.agent_groups[group_name]
    
    def get_agent_groups(self) -> Dict[str, List[str]]:
        """Get all agent groups"""
        return self.agent_groups
    
    def get_agents_in_group(self, group_name: str) -> List[str]:
        """Get agents in a group"""
        return self.agent_groups.get(group_name, [])