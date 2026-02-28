"""ag-ui 消息传递功能"""
from typing import Dict, Any, Optional, AsyncGenerator
from .events import MessageEvent, AguiEventStream


class AguiMessageHandler:
    """ag-ui 消息处理器"""
    def __init__(self, event_stream: AguiEventStream):
        self.event_stream = event_stream
    
    async def send_message(self, role: str, content: str, run_id: str, step_id: Optional[str] = None):
        """发送消息"""
        # 创建消息事件
        message_event = MessageEvent(role, content, run_id, step_id)
        # 发送到事件流
        await self.event_stream.emit(message_event)
        return message_event
    
    async def send_stream_message(self, role: str, content: str, run_id: str, step_id: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """发送流式消息"""
        # 模拟流式消息，将内容分成多个部分发送
        content_parts = content.split(' ')
        for i, part in enumerate(content_parts):
            # 构建当前部分的消息
            current_content = ' '.join(content_parts[:i+1])
            # 创建消息事件
            message_event = MessageEvent(role, current_content, run_id, step_id)
            # 发送到事件流
            await self.event_stream.emit(message_event)
            # 生成事件字典
            yield message_event.to_dict()
    
    def create_message(self, role: str, content: str) -> Dict[str, Any]:
        """创建消息字典"""
        return {
            "role": role,
            "content": content
        }
    
    def validate_message(self, message: Dict[str, Any]) -> bool:
        """验证消息格式"""
        return all(key in message for key in ["role", "content"])


class AguiMessageManager:
    """ag-ui 消息管理器"""
    def __init__(self):
        self.messages: Dict[str, list] = {}  # run_id -> messages
    
    def add_message(self, run_id: str, message: Dict[str, Any]):
        """添加消息到会话"""
        if run_id not in self.messages:
            self.messages[run_id] = []
        self.messages[run_id].append(message)
    
    def get_messages(self, run_id: str) -> list:
        """获取会话的所有消息"""
        return self.messages.get(run_id, [])
    
    def clear_messages(self, run_id: str):
        """清除会话的消息"""
        if run_id in self.messages:
            del self.messages[run_id]


__all__ = [
    "AguiMessageHandler",
    "AguiMessageManager"
]
