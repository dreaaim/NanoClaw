import unittest
from ag_ui.core import RunAgentInput, Message, Context, Tool, State
from nanoclaw.agui.core import (
    agui_context_from_dict,
    agui_message_from_dict,
    agui_tool_from_dict,
    agui_state_from_dict,
)

class TestAguiCore(unittest.TestCase):
    def test_imports(self):
        """测试ag-ui核心模块是否能够正确导入"""
        # 验证核心数据结构能够正确导入
        self.assertIsNotNone(RunAgentInput)
        self.assertIsNotNone(Message)
        self.assertIsNotNone(Context)
        self.assertIsNotNone(Tool)
        self.assertIsNotNone(State)
        
        # 验证辅助函数能够正确导入
        self.assertIsNotNone(agui_context_from_dict)
        self.assertIsNotNone(agui_message_from_dict)
        self.assertIsNotNone(agui_tool_from_dict)
        self.assertIsNotNone(agui_state_from_dict)
    
    def test_context_from_dict(self):
        """测试从字典创建Context对象"""
        data = {
            "description": "Test context",
            "value": "{\"key\": \"value\"}"
        }
        context = agui_context_from_dict(data)
        self.assertEqual(context.description, "Test context")
        self.assertEqual(context.value, "{\"key\": \"value\"}")
        
        # 测试默认值
        empty_context = agui_context_from_dict({})
        self.assertEqual(empty_context.description, "")
        self.assertEqual(empty_context.value, "{}")
    
    def test_message_from_dict(self):
        """测试从字典创建Message对象"""
        data = {
            "role": "assistant",
            "content": "Hello, how can I help you?"
        }
        message = agui_message_from_dict(data)
        self.assertEqual(message.role, "assistant")
        self.assertEqual(message.content, "Hello, how can I help you?")
        
        # 测试默认值
        empty_message = agui_message_from_dict({})
        self.assertEqual(empty_message.role, "user")
        self.assertEqual(empty_message.content, "")
    
    def test_tool_from_dict(self):
        """测试从字典创建Tool对象"""
        data = {
            "name": "test-tool",
            "description": "A test tool",
            "parameters": {"param1": "value1"}
        }
        tool = agui_tool_from_dict(data)
        self.assertEqual(tool.name, "test-tool")
        self.assertEqual(tool.description, "A test tool")
        self.assertEqual(tool.parameters, {"param1": "value1"})
        
        # 测试默认值
        empty_tool = agui_tool_from_dict({})
        self.assertEqual(empty_tool.name, "")
        self.assertEqual(empty_tool.description, "")
        self.assertEqual(empty_tool.parameters, {})
    
    def test_state_from_dict(self):
        """测试从字典创建State对象"""
        data = {
            "agent_id": "test-agent",
            "data": {"key": "value"}
        }
        state = agui_state_from_dict(data)
        self.assertEqual(state.agent_id, "test-agent")
        self.assertEqual(state.data, {"key": "value"})
        
        # 测试默认值
        empty_state = agui_state_from_dict({})
        self.assertEqual(empty_state.agent_id, "")
        self.assertEqual(empty_state.data, {})

if __name__ == "__main__":
    unittest.main()
