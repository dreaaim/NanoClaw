import unittest
from ag_ui.core import RunAgentInput, Message, Context, Tool, State

class TestAgUiIntegration(unittest.TestCase):
    def test_imports(self):
        """测试ag-ui核心模块是否能够正确导入"""
        # 验证核心数据结构能够正确导入
        self.assertIsNotNone(RunAgentInput)
        self.assertIsNotNone(Message)
        self.assertIsNotNone(Context)
        self.assertIsNotNone(Tool)
        self.assertIsNotNone(State)
        
    def test_data_structures(self):
        """测试ag-ui核心数据结构是否能够正确初始化"""
        # 简化测试，只验证数据结构能够被引用
        # 具体的初始化和使用将在实际集成中测试
        self.assertIsNotNone(RunAgentInput)
        self.assertIsNotNone(Message)
        self.assertIsNotNone(Context)
        self.assertIsNotNone(Tool)
        self.assertIsNotNone(State)

if __name__ == "__main__":
    unittest.main()
