import unittest
import asyncio
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from nanoclaw.agui import (
    AguiEvent,
    LifecycleEvent,
    MessageEvent,
    ToolCallEvent,
    StateEvent,
    AguiEventStream,
    AguiMessageHandler,
    AguiMessageManager,
    AguiToolHandler,
    AguiStateManager,
    AguiIntegration,
)

class TestAguiIntegration(unittest.TestCase):
    def setUp(self):
        """设置测试环境"""
        # 创建事件流
        self.event_stream = AguiEventStream()
        # 创建各个组件
        self.message_handler = AguiMessageHandler(self.event_stream)
        self.message_manager = AguiMessageManager()
        self.tool_handler = AguiToolHandler(self.event_stream)
        self.state_manager = AguiStateManager(self.event_stream)
        # 创建集成实例
        self.agui_integration = AguiIntegration()
    
    async def test_event_stream(self):
        """测试事件流"""
        # 发送事件
        await self.event_stream.emit(AguiEvent("test.event", {"key": "value"}))
        # 收集事件
        events = await self.event_stream.collect(1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "test.event")
    
    def test_event_stream_sync(self):
        """同步测试事件流"""
        asyncio.run(self.test_event_stream())
    
    async def test_message_handler(self):
        """测试消息处理器"""
        # 发送消息
        message_event = await self.message_handler.send_message("assistant", "Hello", "run-123")
        self.assertEqual(message_event.data["role"], "assistant")
        self.assertEqual(message_event.data["content"], "Hello")
        # 收集事件
        events = await self.event_stream.collect(1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "message")
    
    def test_message_handler_sync(self):
        """同步测试消息处理器"""
        asyncio.run(self.test_message_handler())
    
    async def test_tool_handler(self):
        """测试工具处理器"""
        # 注册工具
        def test_tool(param):
            return f"Result: {param}"
        self.tool_handler.register_tool("test-tool", test_tool)
        # 调用工具
        result = await self.tool_handler.call_tool("test-tool", {"param": "value"}, "run-123")
        self.assertEqual(result, "Result: value")
        # 收集事件
        events = await self.event_stream.collect(2)  # 工具调用和响应事件
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["type"], "tool.call")
        self.assertEqual(events[1]["type"], "tool.response")
    
    def test_tool_handler_sync(self):
        """同步测试工具处理器"""
        asyncio.run(self.test_tool_handler())
    
    async def test_state_manager(self):
        """测试状态管理器"""
        # 更新状态
        state_event = await self.state_manager.update_state("agent-123", {"key": "value"}, "run-123")
        self.assertEqual(state_event.data["agentId"], "agent-123")
        self.assertEqual(state_event.data["state"], {"key": "value"})
        # 获取状态
        state = self.state_manager.get_state("agent-123")
        self.assertEqual(state, {"key": "value"})
        # 收集事件
        events = await self.event_stream.collect(1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "state.update")
    
    def test_state_manager_sync(self):
        """同步测试状态管理器"""
        asyncio.run(self.test_state_manager())
    
    def test_agui_integration(self):
        """测试 ag-ui 集成"""
        # 测试集成实例创建
        self.assertIsNotNone(self.agui_integration)
        self.assertIsNotNone(self.agui_integration.event_stream)
        self.assertIsNotNone(self.agui_integration.message_handler)
        self.assertIsNotNone(self.agui_integration.tool_handler)
        self.assertIsNotNone(self.agui_integration.state_manager)

if __name__ == "__main__":
    unittest.main()
