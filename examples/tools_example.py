#!/usr/bin/env python3
"""
NanoClaw Tools 模块使用示例

本示例展示如何使用 NanoClaw Tools 模块的各种功能：
1. 使用 @tool 装饰器创建函数工具
2. 使用工具注册表
3. 代码解释器
4. 文件搜索
5. Web 搜索
6. MCP 工具
7. 内置工具
8. 工具执行器

运行方式: python examples/tools_example.py
"""

import asyncio
import json
import os
import tempfile
from pathlib import Path

# 导入 Tools 模块
from nanoclaw.tools import (
    # 基础
    BaseTool,
    ToolRegistry,
    DuplicateToolError,
    ToolNotFoundError,
    
    # 装饰器
    tool,
    get_global_registry,
    FunctionTool,
    
    # 工具实现
    CodeInterpreter,
    FileSearchTool,
    FileIndexer,
    WebSearchTool,
    SearchResult,
    ExecTool,
    HTTPRequestTool,
    CalculatorTool,
    register_builtin_tools,
    get_builtin_tools,
    
    # 执行器
    ToolExecutor,
    ExecutionResult,
    get_default_executor,
)


# ============================================================
# 示例 1: 使用 @tool 装饰器创建函数工具
# ============================================================

@tool(
    name="add",
    description="计算两个数的和",
    category="math"
)
def add(a: int, b: int) -> int:
    """加法计算"""
    return a + b


@tool(
    name="multiply",
    description="计算两个数的乘积",
    category="math"
)
def multiply(a: int, b: int) -> int:
    """乘法计算"""
    return a * b


@tool(
    name="greet",
    description="生成问候语",
    category="utility"
)
def greet(name: str, greeting: str = "Hello") -> str:
    """生成问候消息"""
    return f"{greeting}, {name}!"


@tool(
    name="uppercase",
    description="将文本转换为大写",
    category="text"
)
def uppercase(text: str) -> str:
    """转大写"""
    return text.upper()


def demo_function_tools():
    """演示函数工具"""
    print("\n" + "="*60)
    print("示例 1: 函数工具 (@tool 装饰器)")
    print("="*60)
    
    # 使用全局注册表
    registry = get_global_registry()
    
    # 获取已注册的工具
    tools = registry.list_all()
    print(f"\n已注册的工具: {list(tools.keys())}")
    
    # 执行工具
    print("\n执行工具:")
    result = add.execute(a=5, b=3)
    print(f"  add(5, 3) = {result}")
    
    result = greet.execute(name="Alice", greeting="Hi")
    print(f"  greet('Alice', 'Hi') = {result}")
    
    # 获取工具 schema（OpenAI 格式）
    print("\n工具 Schema:")
    schema = uppercase.get_schema()
    print(f"  {json.dumps(schema, indent=2, ensure_ascii=False)}")


# ============================================================
# 示例 2: 工具注册表
# ============================================================

class CustomTool(BaseTool):
    """自定义工具示例"""
    
    def __init__(self):
        super().__init__(
            name="custom_tool",
            description="这是一个自定义工具",
            category="custom"
        )
    
    def execute(self, **kwargs):
        return f"自定义工具执行: {kwargs}"
    
    def get_schema(self):
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "param1": {"type": "string"}
                    }
                }
            }
        }


def demo_tool_registry():
    """演示工具注册表"""
    print("\n" + "="*60)
    print("示例 2: 工具注册表")
    print("="*60)
    
    # 创建独立注册表
    registry = ToolRegistry()
    
    # 注册工具
    custom_tool = CustomTool()
    registry.register(custom_tool)
    print(f"\n注册自定义工具: {custom_tool.name}")
    
    # 注册已有函数工具
    registry.register(add)
    registry.register(multiply)
    
    # 获取工具
    tool = registry.get("custom_tool")
    print(f"获取工具: {tool.name if tool else 'None'}")
    
    # 列出所有工具
    all_tools = registry.list_all()
    print(f"所有工具: {list(all_tools.keys())}")
    
    # 按类别筛选
    math_tools = registry.list_by_category("math")
    print(f"数学工具: {list(math_tools.keys())}")
    
    # 获取所有 schema
    schemas = registry.get_all_schemas()
    print(f"Schema 数量: {len(schemas)}")
    
    # 搜索工具
    results = registry.search("greet")
    print(f"搜索 'greet' 结果: {[r.name for r in results]}")
    
    # 错误处理
    try:
        registry.register(CustomTool())  # 重复注册
    except DuplicateToolError:
        print("\n捕获 DuplicateToolError: 工具已存在")
    
    try:
        registry.get_or_raise("nonexistent")  # 获取不存在的工具
    except ToolNotFoundError:
        print("捕获 ToolNotFoundError: 工具不存在")


# ============================================================
# 示例 3: 代码解释器
# ============================================================

def demo_code_interpreter():
    """演示代码解释器"""
    print("\n" + "="*60)
    print("示例 3: 代码解释器")
    print("="*60)
    
    # 创建代码解释器
    interpreter = CodeInterpreter(timeout=10)
    
    # 执行简单代码
    print("\n执行简单计算:")
    result = interpreter.execute(code="2 + 2")
    print(f"  结果: {result}")
    
    # 执行复杂代码
    print("\n执行复杂代码:")
    code = """
import json

data = {
    "numbers": list(range(5)),
    "squared": [x**2 for x in range(5)]
}
json.dumps(data)
"""
    result = interpreter.execute(code=code)
    print(f"  结果: {result}")
    
    # 错误处理
    print("\n执行错误代码:")
    result = interpreter.execute(code="1/0")
    print(f"  结果: {result}")
    
    # 超时示例
    print("\n执行超时代码:")
    result = interpreter.execute(code="import time; time.sleep(20)")
    print(f"  结果: {result}")


# ============================================================
# 示例 4: 文件搜索
# ============================================================

def demo_file_search():
    """演示文件搜索"""
    print("\n" + "="*60)
    print("示例 4: 文件搜索")
    print("="*60)
    
    # 创建文件索引器和搜索工具
    indexer = FileIndexer()
    search_tool = FileSearchTool(indexer=indexer)
    
    # 添加文件到索引
    files = {
        "example.py": '''
def hello():
    """Hello function"""
    print("Hello World")

def goodbye():
    """Goodbye function"""
    print("Goodbye")
''',
        "utils.py": '''
def calculate(a, b):
    """Calculate sum"""
    return a + b

def multiply(a, b):
    """Multiply numbers"""
    return a * b
''',
        "readme.md": '''
# Example Project

This is an example project.
'''
    }
    
    for filename, content in files.items():
        indexer.add_file(filename, content)
    
    print(f"\n索引文件数: {len(files)}")
    
    # 搜索内容
    print("\n搜索 'Hello':")
    results = search_tool.execute(query="Hello", mode="content")
    for r in results:
        print(f"  文件: {r.file_path}")
        print(f"  内容: {r.content[:50]}...")
    
    # 搜索路径
    print("\n搜索 '.py' 文件:")
    results = search_tool.execute(query=".py", mode="path")
    for r in results:
        print(f"  文件: {r.file_path}")
    
    # 组合搜索
    print("\n组合搜索 'function':")
    results = search_tool.execute(query="function", mode="both")
    for r in results:
        print(f"  文件: {r.file_path}, 匹配: {r.matches}")


# ============================================================
# 示例 5: Web 搜索
# ============================================================

def demo_web_search():
    """演示 Web 搜索"""
    print("\n" + "="*60)
    print("示例 5: Web 搜索")
    print("="*60)
    
    # 创建 Web 搜索工具
    search_tool = WebSearchTool(engine="duckduckgo")
    
    # 执行搜索
    print("\n执行搜索 'Python programming':")
    results = search_tool.execute(query="Python programming", limit=3)
    
    for i, result in enumerate(results, 1):
        print(f"\n结果 {i}:")
        print(f"  标题: {result.title}")
        print(f"  URL: {result.url}")
        print(f"  摘要: {result.snippet[:100]}...")


# ============================================================
# 示例 6: 内置工具
# ============================================================

def demo_builtin_tools():
    """演示内置工具"""
    print("\n" + "="*60)
    print("示例 6: 内置工具")
    print("="*60)
    
    # 注册内置工具
    register_builtin_tools()
    
    # 获取内置工具
    tools = get_builtin_tools()
    print(f"\n内置工具: {[t.name for t in tools]}")
    
    # CalculatorTool
    print("\n计算器工具:")
    calc = CalculatorTool()
    
    result = calc.execute(expression="2 + 3 * 4")
    print(f"  2 + 3 * 4 = {result}")
    
    result = calc.execute(expression="sqrt(16) + pow(2, 3)")
    print(f"  sqrt(16) + pow(2, 3) = {result}")
    
    # ExecTool
    print("\n执行工具:")
    exec_tool = ExecTool(timeout=5)
    
    result = exec_tool.execute(command="echo Hello World")
    print(f"  stdout: {result.stdout.strip()}")
    print(f"  stderr: {result.stderr.strip()}")
    print(f"  returncode: {result.returncode}")
    
    # HTTPRequestTool
    print("\nHTTP 请求工具:")
    http_tool = HTTPRequestTool()
    
    try:
        result = http_tool.execute(
            url="https://httpbin.org/get",
            method="GET"
        )
        print(f"  状态码: {result.status_code}")
        print(f"  响应: {result.text[:100]}...")
    except Exception as e:
        print(f"  请求失败: {e}")


# ============================================================
# 示例 7: 工具执行器
# ============================================================

def demo_tool_executor():
    """演示工具执行器"""
    print("\n" + "="*60)
    print("示例 7: 工具执行器")
    print("="*60)
    
    # 注册内置工具
    register_builtin_tools()
    
    # 创建工具执行器
    executor = ToolExecutor(
        enable_cache=True,
        enable_logging=True,
        cache_ttl=60
    )
    
    # 执行工具
    print("\n执行工具:")
    result = executor.execute(
        "calculator",
        {"expression": "100 / 5"}
    )
    print(f"  结果: {result.result}")
    print(f"  执行时间: {result.execution_time}ms")
    print(f"  成功: {result.success}")
    
    # 再次执行（使用缓存）
    print("\n再次执行（缓存）:")
    result = executor.execute(
        "calculator",
        {"expression": "100 / 5"}
    )
    print(f"  结果: {result.result}")
    print(f"  执行时间: {result.execution_time}ms")
    
    # 批量执行
    print("\n批量执行:")
    results = executor.execute_many([
        ("calculator", {"expression": "2+2"}),
        ("calculator", {"expression": "3*3"}),
        ("calculator", {"expression": "10-5"}),
    ])
    for r in results:
        print(f"  {r.tool_name}: {r.result}")
    
    # 异步执行
    print("\n异步执行:")
    
    async def async_demo():
        return await executor.execute_async(
            "calculator",
            {"expression": "sqrt(25)"}
        )
    
    result = asyncio.run(async_demo())
    print(f"  结果: {result.result}")


# ============================================================
# 示例 8: MCP 工具（模拟）
# ============================================================

def demo_mcp_tools():
    """演示 MCP 工具"""
    print("\n" + "="*60)
    print("示例 8: MCP 工具")
    print("="*60)
    
    # 注意: 实际使用需要 MCP 服务器
    # 这里演示 MCP 工具类的结构
    
    from nanoclaw.tools import (
        MCPConnectionConfig,
        ConnectionType,
        MCPTool,
        MCPToolDefinition,
    )
    
    # 创建 MCP 连接配置
    config = MCPConnectionConfig(
        connection_type=ConnectionType.LOCAL,
        endpoint="http://localhost:3000",
        auth_token=None,
    )
    
    print(f"\nMCP 配置:")
    print(f"  类型: {config.connection_type}")
    print(f"  端点: {config.endpoint}")
    
    # 创建 MCP 工具定义
    tool_def = MCPToolDefinition(
        name="mcp_tool_example",
        description="Example MCP tool",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"}
            }
        }
    )
    
    print(f"\nMCP 工具定义:")
    print(f"  名称: {tool_def.name}")
    print(f"  描述: {tool_def.description}")
    
    print("\n注意: 实际使用需要连接到 MCP 服务器")
    print("  本地 MCP: MCPClientFactory.create_client(ConnectionType.LOCAL, ...)")
    print("  托管 MCP: MCPClientFactory.create_client(ConnectionType.HOSTED, ...)")


# ============================================================
# 主函数
# ============================================================

def main():
    """主函数"""
    print("="*60)
    print("NanoClaw Tools 模块示例")
    print("="*60)
    
    # 运行所有演示
    demo_function_tools()
    demo_tool_registry()
    demo_code_interpreter()
    demo_file_search()
    demo_web_search()
    demo_builtin_tools()
    demo_tool_executor()
    demo_mcp_tools()
    
    print("\n" + "="*60)
    print("所有示例执行完成!")
    print("="*60)


if __name__ == "__main__":
    main()
