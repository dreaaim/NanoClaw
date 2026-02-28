import unittest
import asyncio
import sys
import os

# 直接导入events模块，避免导入nanoclaw包
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'nanoclaw', 'agui')))

from events import (
    AguiEvent,
    LifecycleEvent,
    MessageEvent,
    ToolCallEvent,
    StateEvent,
    AguiEventStream,
    EVENT_TYPES,
)

class TestAguiEventsDirect(unittest.TestCase):
    def test_event_creation(self):
        """测试事件创建"""
        # 测试基础事件
        base_event = AguiEvent("test.event", {"key": "value"})
        self.assertEqual(base_event.event_type, "test.event")
        self.assertEqual(base_event.data, {"key": "value"})
        
        # 测试生命周期事件
        lifecycle_event = LifecycleEvent("start", "run-123")
        self.assertEqual(lifecycle_event.event_type, "lifecycle.start")
        self.assertEqual(lifecycle_event.data["runId"], "run-123")
        
        # 测试消息事件
        message_event = MessageEvent("assistant", "Hello", "run-123")
        self.assertEqual(message_event.event_type, "message")
        self.assertEqual(message_event.data["role"], "assistant")
        self.assertEqual(message_event.data["content"], "Hello")
        
        # 测试工具调用事件
        tool_event = ToolCallEvent("call", "test-tool", {"param": "value"}, "run-123")
        self.assertEqual(tool_event.event_type, "tool.call")
        self.assertEqual(tool_event.data["toolName"], "test-tool")
        
        # 测试状态事件
        state_event = StateEvent("agent-123", {"key": "value"}, "run-123")
        self.assertEqual(state_event.event_type, "state.update")
        self.assertEqual(state_event.data["agentId"], "agent-123")
    
    def test_event_to_dict(self):
        """测试事件转换为字典"""
        event = AguiEvent("test.event", {"key": "value"})
        event_dict = event.to_dict()
        self.assertEqual(event_dict["type"], "test.event")
        self.assertEqual(event_dict["data"], {"key": "value"})
        self.assertIn("timestamp", event_dict)
    
    async def test_event_stream(self):
        """测试事件流"""
        stream = AguiEventStream()
        
        # 发送事件
        await stream.emit(AguiEvent("test.event1", {"key1": "value1"}))
        await stream.emit(AguiEvent("test.event2", {"key2": "value2"}))
        
        # 收集事件
        events = await stream.collect(2)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["type"], "test.event1")
        self.assertEqual(events[1]["type"], "test.event2")
    
    def test_event_stream_sync(self):
        """同步测试事件流"""
        asyncio.run(self.test_event_stream())
    
    def test_event_types(self):
        """测试事件类型常量"""
        self.assertIn("lifecycle", EVENT_TYPES)
        self.assertIn("tool", EVENT_TYPES)
        self.assertIn("start", EVENT_TYPES["lifecycle"])
        self.assertIn("call", EVENT_TYPES["tool"])

if __name__ == "__main__":
    unittest.main()
