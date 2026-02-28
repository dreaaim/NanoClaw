"""ag-ui 事件流处理"""
import asyncio
import time
from typing import List, Dict, Any, Optional, AsyncGenerator


class AguiEvent:
    """ag-ui 事件基类"""
    def __init__(self, event_type: str, data: Dict[str, Any]):
        self.event_type = event_type
        self.data = data
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """将事件转换为字典"""
        return {
            "type": self.event_type,
            "data": self.data,
            "timestamp": self.timestamp
        }


class LifecycleEvent(AguiEvent):
    """生命周期事件"""
    def __init__(self, event_type: str, run_id: str, step_id: Optional[str] = None):
        super().__init__(
            event_type=f"lifecycle.{event_type}",
            data={
                "runId": run_id,
                "stepId": step_id
            }
        )


class MessageEvent(AguiEvent):
    """消息事件"""
    def __init__(self, role: str, content: str, run_id: str, step_id: Optional[str] = None):
        super().__init__(
            event_type="message",
            data={
                "role": role,
                "content": content,
                "runId": run_id,
                "stepId": step_id
            }
        )


class ToolCallEvent(AguiEvent):
    """工具调用事件"""
    def __init__(self, event_type: str, tool_name: str, tool_params: Dict[str, Any], run_id: str, step_id: Optional[str] = None):
        super().__init__(
            event_type=f"tool.{event_type}",
            data={
                "toolName": tool_name,
                "toolParams": tool_params,
                "runId": run_id,
                "stepId": step_id
            }
        )


class StateEvent(AguiEvent):
    """状态更新事件"""
    def __init__(self, agent_id: str, state_data: Dict[str, Any], run_id: str):
        super().__init__(
            event_type="state.update",
            data={
                "agentId": agent_id,
                "state": state_data,
                "runId": run_id
            }
        )


class AguiEventStream:
    """ag-ui 事件流"""
    def __init__(self):
        self.event_queue: asyncio.Queue[AguiEvent] = asyncio.Queue()
    
    async def emit(self, event: AguiEvent):
        """发送事件到事件流"""
        await self.event_queue.put(event)
    
    async def stream(self) -> AsyncGenerator[Dict[str, Any], None]:
        """流式输出事件"""
        while True:
            event = await self.event_queue.get()
            yield event.to_dict()
            self.event_queue.task_done()
    
    async def collect(self, max_events: Optional[int] = None) -> List[Dict[str, Any]]:
        """收集事件"""
        events = []
        count = 0
        while max_events is None or count < max_events:
            try:
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                events.append(event.to_dict())
                self.event_queue.task_done()
                count += 1
            except asyncio.TimeoutError:
                break
        return events


# 事件类型常量
EVENT_TYPES = {
    "lifecycle": {
        "start": "start",
        "step_start": "step.start",
        "step_complete": "step.complete",
        "complete": "complete",
        "error": "error"
    },
    "tool": {
        "call": "call",
        "response": "response",
        "error": "error"
    }
}


__all__ = [
    "AguiEvent",
    "LifecycleEvent",
    "MessageEvent",
    "ToolCallEvent",
    "StateEvent",
    "AguiEventStream",
    "EVENT_TYPES"
]
