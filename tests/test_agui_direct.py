import unittest
from ag_ui.core import RunAgentInput, Message, Context, Tool, State

class TestAguiDirect(unittest.TestCase):
    def test_imports(self):
        """测试ag-ui核心模块是否能够正确导入"""
        # 验证核心数据结构能够正确导入
        self.assertIsNotNone(RunAgentInput)
        self.assertIsNotNone(Message)
        self.assertIsNotNone(Context)
        self.assertIsNotNone(Tool)
        self.assertIsNotNone(State)
    
    def test_context_creation(self):
        """测试创建Context对象"""
        context = Context(
            description="Test context",
            value="{\"key\": \"value\"}"
        )
        self.assertEqual(context.description, "Test context")
        self.assertEqual(context.value, "{\"key\": \"value\"}")
    
    def test_message_creation(self):
        """测试创建Message对象"""
        message = Message(
            role="assistant",
            content="Hello, how can I help you?"
        )
        self.assertEqual(message.role, "assistant")
        self.assertEqual(message.content, "Hello, how can I help you?")
    
    def test_tool_creation(self):
        """测试创建Tool对象"""
        tool = Tool(
            name="test-tool",
            description="A test tool",
            parameters={"param1": "value1"}
        )
        self.assertEqual(tool.name, "test-tool")
        self.assertEqual(tool.description, "A test tool")
        self.assertEqual(tool.parameters, {"param1": "value1"})
    
    def test_state_creation(self):
        """测试创建State对象"""
        state = State(
            agent_id="test-agent",
            data={"key": "value"}
        )
        self.assertEqual(state.agent_id, "test-agent")
        self.assertEqual(state.data, {"key": "value"})

if __name__ == "__main__":
    unittest.main()
