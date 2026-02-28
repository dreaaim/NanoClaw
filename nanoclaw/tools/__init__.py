"""Tools module - Agent tool infrastructure"""

from .base import BaseTool
from .registry import ToolRegistry, DuplicateToolError, ToolNotFoundError
from .decorator import FunctionTool, tool, get_global_registry
from .code_interpreter import CodeInterpreter, ExecutionTimeoutError, ExecutionMemoryError
from .file_search import FileSearchTool, FileIndexer, SearchResult as FileSearchResult
from .web_search import WebSearchTool, SearchResult
from .mcp_tool import (
    MCPClient,
    MCPConnectionConfig,
    MCPTool,
    HostedMCPClient,
    LocalMCPClient,
    ConnectionType,
    MCPToolDefinition,
    MCPClientFactory
)
from .builtin_tools import (
    ExecTool,
    HTTPRequestTool,
    CalculatorTool,
    register_builtin_tools,
    get_builtin_tools
)
from .executor import (
    ExecutionResult,
    ToolExecutor,
    ExecutionLog,
    get_default_executor
)

__all__ = [
    "BaseTool",
    "ToolRegistry",
    "DuplicateToolError",
    "ToolNotFoundError",
    "FunctionTool",
    "tool",
    "get_global_registry",
    "CodeInterpreter",
    "ExecutionTimeoutError",
    "ExecutionMemoryError",
    "FileSearchTool",
    "FileIndexer",
    "FileSearchResult",
    "WebSearchTool",
    "SearchResult",
    "MCPClient",
    "MCPConnectionConfig",
    "MCPTool",
    "HostedMCPClient",
    "LocalMCPClient",
    "ConnectionType",
    "MCPToolDefinition",
    "MCPClientFactory",
    "ExecTool",
    "HTTPRequestTool",
    "CalculatorTool",
    "register_builtin_tools",
    "get_builtin_tools",
    "ExecutionResult",
    "ToolExecutor",
    "ExecutionLog",
    "get_default_executor",
]
