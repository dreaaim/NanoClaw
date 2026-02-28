"""Test built-in tools functionality"""

import pytest
from nanoclaw.tools.builtin_tools import ExecTool, HTTPRequestTool, CalculatorTool

class TestExecTool:
    """Test ExecTool functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.exec_tool = ExecTool()
    
    def test_safe_command(self):
        """Test executing a safe command"""
        # 测试执行安全命令
        result = self.exec_tool.execute(command="echo hello world")
        assert result["success"] is True
        assert "hello world" in result["stdout"]
        assert result["returncode"] == 0
    
    def test_dangerous_command(self):
        """Test executing a dangerous command"""
        # 测试执行危险命令（应该被阻止）
        result = self.exec_tool.execute(command="rm -rf /")
        assert result["success"] is False
        assert "forbidden pattern" in result["error"]
    
    def test_timeout(self):
        """Test command timeout"""
        # 测试命令超时
        # 在 Windows 上使用 ping 命令来模拟超时
        result = self.exec_tool.execute(command="ping -n 5 localhost", timeout=1)
        assert result["success"] is False
        assert "timed out" in result.get("error", "") or "timeout" in result.get("stderr", "").lower()
    
    def test_get_schema(self):
        """Test getting tool schema"""
        schema = self.exec_tool.get_schema()
        assert schema["function"]["name"] == "exec"
        assert "command" in schema["function"]["parameters"]["required"]

class TestHTTPRequestTool:
    """Test HTTPRequestTool functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.http_tool = HTTPRequestTool()
    
    def test_get_request(self):
        """Test making a GET request"""
        # 测试简单的GET请求
        result = self.http_tool.execute(url="https://httpbin.org/get", method="GET")
        assert result["success"] is True
        assert result["status_code"] == 200
        assert "url" in result["body"]
    
    def test_post_request(self):
        """Test making a POST request"""
        # 测试POST请求
        test_data = {"key": "value"}
        result = self.http_tool.execute(
            url="https://httpbin.org/post", 
            method="POST", 
            json=test_data
        )
        assert result["success"] is True
        assert result["status_code"] == 200
        assert result["body"]["json"] == test_data
    
    def test_timeout(self):
        """Test request timeout"""
        # 测试请求超时
        result = self.http_tool.execute(
            url="https://httpbin.org/delay/5", 
            method="GET", 
            timeout=1
        )
        assert result["success"] is False
        assert "timed out" in result["error"]
    
    def test_get_schema(self):
        """Test getting tool schema"""
        schema = self.http_tool.get_schema()
        assert schema["function"]["name"] == "http_request"
        assert "url" in schema["function"]["parameters"]["required"]
        assert "method" in schema["function"]["parameters"]["required"]

class TestCalculatorTool:
    """Test CalculatorTool functionality"""
    
    def setup_method(self):
        """Set up test environment"""
        self.calc_tool = CalculatorTool()
    
    def test_basic_operations(self):
        """Test basic arithmetic operations"""
        # 测试基本算术运算
        test_cases = [
            ("2 + 2", 4),
            ("5 - 3", 2),
            ("3 * 4", 12),
            ("10 / 2", 5),
            ("2 ** 3", 8),
            ("10 % 3", 1),
        ]
        
        for expression, expected in test_cases:
            result = self.calc_tool.execute(expression=expression)
            assert result["success"] is True
            assert result["result"] == expected
    
    def test_math_functions(self):
        """Test math functions"""
        # 测试数学函数
        test_cases = [
            ("abs(-5)", 5),
            ("sqrt(16)", 4),
            ("sin(0)", 0),
            ("cos(0)", 1),
            ("log(1)", 0),
            ("exp(0)", 1),
        ]
        
        for expression, expected in test_cases:
            result = self.calc_tool.execute(expression=expression)
            assert result["success"] is True
            # 由于浮点数精度问题，使用近似比较
            assert abs(result["result"] - expected) < 0.0001
    
    def test_error_handling(self):
        """Test error handling"""
        # 测试错误处理
        test_cases = [
            "1 / 0",  # 除零错误
            "unknown_function(1)",  # 未知函数
            "",  # 空表达式
        ]
        
        for expression in test_cases:
            result = self.calc_tool.execute(expression=expression)
            assert result["success"] is False
            assert result["error"] is not None
    
    def test_get_schema(self):
        """Test getting tool schema"""
        schema = self.calc_tool.get_schema()
        assert schema["function"]["name"] == "calculator"
        assert "expression" in schema["function"]["parameters"]["required"]
