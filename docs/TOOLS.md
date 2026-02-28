# NanoClaw Tools 模块使用指南

## 概述

Tools 模块为 NanoClaw 提供了强大的 Agent 工具扩展能力，支持多种工具类型，包括函数工具、代码解释器、文件搜索、Web 搜索、MCP 工具等。

## 快速开始

### 安装依赖

```bash
pip install nanoclaw
```

### 基本用法

```python
from nanoclaw.tools import tool, ToolRegistry, get_global_registry

# 使用 @tool 装饰器创建工具
@tool(name="greet", description="问候用户")
def greet(name: str) -> str:
    return f"Hello, {name}!"

# 工具已自动注册到全局注册表
registry = get_global_registry()
tools = registry.list_all()
print(f"已注册工具: {list(tools.keys())}")
```

## 工具类型

### 1. 函数工具 (Function Tool)

使用 `@tool` 装饰器将 Python 函数转换为 Agent 工具：

```python
from nanoclaw.tools import tool, get_global_registry

@tool(
    name="calculator",
    description="执行数学计算",
    category="utility"
)
def calculate(expression: str) -> float:
    """计算数学表达式"""
    import ast
    allowed_ops = {
        ast.Add: '+', ast.Sub: '-', 
        ast.Mult: '*', ast.Div: '/',
        ast.Pow: '**', ast.Mod: '%'
    }
    
    tree = ast.parse(expression, mode='eval')
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and type(node.op) not in allowed_ops:
            raise ValueError(f"不支持的操作: {type(node.op)}")
    
    return eval(expression)

# 调用工具
result = calculate.execute(expression="2 + 3 * 4")
print(result)  # 14

# 获取 OpenAI 格式的工具定义
schema = calculate.get_schema()
print(schema)
```

### 2. 代码解释器 (Code Interpreter)

在沙盒环境中执行 Python 代码：

```python
from nanoclaw.tools import CodeInterpreter

# 创建代码解释器实例
interpreter = CodeInterpreter(timeout=30)

# 执行代码
result = interpreter.execute(code="""
import json

data = {"result": [i**2 for i in range(5)]}
json.dumps(data)
""")

print(result)
# {'success': True, 'output': '{"result": [0, 1, 4, 9, 16]}', 'error': None}
```

### 3. 文件搜索 (File Search)

搜索已索引的文件内容：

```python
from nanoclaw.tools import FileSearchTool, FileIndexer

# 创建文件搜索工具
search_tool = FileSearchTool()

# 添加文件到索引
indexer = FileIndexer()
indexer.add_file("example.py", """
def hello():
    print("Hello World")
""")

indexer.add_file("utils.py", """
def calculate(a, b):
    return a + b
""")

# 搜索文件
results = search_tool.execute(
    query="hello",
    mode="content",
    case_sensitive=False
)

for result in results:
    print(f"文件: {result.file_path}")
    print(f"匹配内容: {result.content}")
```

### 4. Web 搜索

使用多种搜索引擎进行 Web 搜索：

```python
from nanoclaw.tools import WebSearchTool

# 使用 DuckDuckGo（默认，无需 API Key）
search_tool = WebSearchTool(engine="duckduckgo")
results = search_tool.execute(query="Python async tutorial", limit=5)

for result in results:
    print(f"标题: {result.title}")
    print(f"链接: {result.url}")
    print(f"摘要: {result.snippet}")
    print()

# 使用 Google（需要 API Key）
google_search = WebSearchTool(
    engine="google",
    api_key="YOUR_GOOGLE_API_KEY"
)
```

### 5. MCP 工具

连接 MCP 服务器使用外部工具：

```python
from nanoclaw.tools import MCPClientFactory, ConnectionType

# 连接本地 MCP 服务器
local_client = MCPClientFactory.create_client(
    connection_type=ConnectionType.LOCAL,
    endpoint="http://localhost:3000",
    command="npx",
    args=["-y", "@example/mcp-server"]
)
local_client.connect()

# 发现可用工具
tools = local_client.get_tools()
print(f"可用工具: {[t.name for t in tools]}")

# 调用工具
result = local_client.call_tool("tool_name", {"param": "value"})

# 连接托管 MCP（Microsoft Foundry）
hosted_client = MCPClientFactory.create_client(
    connection_type=ConnectionType.HOSTED,
    endpoint="https://foundry.example.com",
    auth_token="YOUR_TOKEN",
    project_id="YOUR_PROJECT"
)
```

### 6. 内置工具

#### ExecTool - 执行 Shell 命令

```python
from nanoclaw.tools import ExecTool, register_builtin_tools

# 注册内置工具
register_builtin_tools()

# 创建执行工具
exec_tool = ExecTool(timeout=10)

# 执行命令
result = exec_tool.execute(command="echo Hello World")
print(result.stdout)  # "Hello World\n"
print(result.stderr)  # ""
print(result.returncode)  # 0
```

#### HTTPRequestTool - HTTP 请求

```python
from nanoclaw.tools import HTTPRequestTool

http_tool = HTTPRequestTool()

# GET 请求
result = http_tool.execute(
    url="https://api.github.com/users/octocat",
    method="GET"
)
print(result.json())

# POST 请求
result = http_tool.execute(
    url="https://api.example.com/data",
    method="POST",
    json={"name": "test", "value": 123}
)
```

#### CalculatorTool - 计算器

```python
from nanoclaw.tools import CalculatorTool

calc = CalculatorTool()

# 基本运算
result = calc.execute(expression="2 + 3 * 4")
print(result)  # 14

# 数学函数
result = calc.execute(expression="sqrt(16) + pow(2, 3)")
print(result)  # 12.0
```

## 工具注册表

### 使用 ToolRegistry

```python
from nanoclaw.tools import BaseTool, ToolRegistry, DuplicateToolError

# 创建注册表
registry = ToolRegistry()

# 注册工具
class MyTool(BaseTool):
    def __init__(self):
        super().__init__(
            name="my_tool",
            description="我的自定义工具",
            category="custom"
        )
    
    def execute(self, **kwargs):
        return f"执行: {kwargs}"

registry.register(MyTool())

# 获取工具
tool = registry.get("my_tool")
result = tool.execute(value="test")

# 列出工具
all_tools = registry.list_all()
print(f"所有工具: {list(all_tools.keys())}")

# 按类别筛选
utils = registry.list_by_category("utility")

# 获取 OpenAI 格式的工具定义
schemas = registry.get_all_schemas()
```

## 工具执行器

### 使用 ToolExecutor

```python
from nanoclaw.tools import (
    ToolExecutor, ExecutionResult, 
    register_builtin_tools
)

# 注册内置工具
register_builtin_tools()

# 创建执行器
executor = ToolExecutor(enable_cache=True, enable_logging=True)

# 同步执行
result = executor.execute("calculator", {
    "expression": "10 + 20"
})
print(f"结果: {result.result}")
print(f"执行时间: {result.execution_time}ms")

# 异步执行
import asyncio
async def async_demo():
    result = await executor.execute_async("web_search", {
        "query": "Python tutorial",
        "limit": 3
    })
    return result

result = asyncio.run(async_demo())

# 批量执行
results = executor.execute_many([
    ("calculator", {"expression": "2+2"}),
    ("calculator", {"expression": "3*3"}),
])
```

## 高级用法

### 自定义工具类

```python
from nanoclaw.tools import BaseTool, ToolRegistry
from typing import Any, Dict

class DatabaseTool(BaseTool):
    def __init__(self, connection_string: str):
        super().__init__(
            name="database",
            description="数据库操作工具",
            category="data"
        )
        self.connection_string = connection_string
    
    def execute(self, operation: str, query: str, **kwargs) -> Dict[str, Any]:
        if operation == "select":
            return {"rows": [], "count": 0}
        elif operation == "insert":
            return {"affected_rows": 1}
        return {"error": "Unknown operation"}
    
    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "operation": {
                            "type": "string",
                            "enum": ["select", "insert", "update", "delete"]
                        },
                        "query": {"type": "string"}
                    },
                    "required": ["operation", "query"]
                }
            }
        }

# 使用自定义工具
db_tool = DatabaseTool("postgresql://localhost/mydb")
registry = ToolRegistry()
registry.register(db_tool)
```

### 工具审批

```python
from nanoclaw.tools import ToolExecutor

def approval_handler(tool_name: str, params: dict) -> bool:
    """自定义审批逻辑"""
    # 危险命令需要确认
    dangerous_patterns = ["rm", "del", "format"]
    for pattern in dangerous_patterns:
        if pattern in str(params):
            return False  # 拒绝执行
    return True

executor = ToolExecutor(approval_handler=approval_handler)
```

## 错误处理

```python
from nanoclaw.tools import (
    ToolRegistry, ToolNotFoundError, 
    DuplicateToolError
)

registry = ToolRegistry()

try:
    registry.register(MyTool())
except DuplicateToolError:
    print("工具已存在")

try:
    tool = registry.get_or_raise("nonexistent")
except ToolNotFoundError:
    print("工具不存在")
```

## 配置选项

| 选项 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `timeout` | int | 60 | 工具执行超时（秒） |
| `enable_cache` | bool | False | 启用结果缓存 |
| `enable_logging` | bool | False | 启用执行日志 |
| `cache_ttl` | int | 3600 | 缓存过期时间（秒） |

## 相关文档

- [Skills 模块使用指南](./SKILLS.md)
- [Agent 集成](./AGUI_INTEGRATION.md)
- [API 参考](../nanoclaw/tools/)
