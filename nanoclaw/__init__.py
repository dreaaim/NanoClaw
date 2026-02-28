# NanoClaw package

__version__ = "0.1.0"

# API module
from .api.routes import router as api_router
from .api.middleware import setup_middleware

# Agent module
from .agent.manager import AgentManager, Agent
from .agent.communication import AgentCommunication
from .agent.lifecycle import AgentLifecycleManager, AgentStatus
from .agent.memory import AgentMemory
from .agent.tool import AgentTool, ToolRegistry, ToolExecutor

# Tools module
from .tools import (
    BaseTool,
    ToolRegistry,
    ToolExecutor,
    FunctionTool,
    tool,
    get_global_registry,
    CodeInterpreter,
    FileSearchTool,
    FileIndexer,
    WebSearchTool,
    SearchResult,
    MCPClient,
    MCPConnectionConfig,
    MCPTool,
    HostedMCPClient,
    LocalMCPClient,
    ConnectionType,
    MCPToolDefinition,
    MCPClientFactory,
    ExecTool,
    HTTPRequestTool,
    CalculatorTool,
    register_builtin_tools,
    get_builtin_tools,
    ExecutionResult,
    ExecutionLog,
    get_default_executor,
    DuplicateToolError,
    ToolNotFoundError,
    ExecutionTimeoutError,
    ExecutionMemoryError,
)

# MCP module
from .mcp.protocol import MCPRequest, MCPResponse, MCPError
from .mcp.handler import MCPHandler

# Skill module
from .skill.base import FileSkill, Skill, SkillMetadata
from .skill.executor import SkillExecutor
from .skill.loader import SkillInfo, SkillLoader, ValidationError
from .skill.parser import SkillDefinition, SkillParser
from .skill.provider import (
    DisclosurePhase,
    FileAgentSkillsProvider,
    ToolDefinition,
)
from .skill.registry import SkillRegistry

# Workflow module
from .workflow.engine import WorkflowExecutor, SyncWorkflowExecutor, AsyncWorkflowExecutor
from .workflow.parser import WorkflowParser
from .workflow.manager import WorkflowManager

# Model module
from .model.openai import OpenAIClient
from .model.cache import ResponseCache

# Observability module
from .observability.tracing import Tracing
from .observability.metrics import Metrics
from .observability.logging import Logging
from .observability.decorators import trace, monitor, log

# Sandbox module
from .sandbox.docker import DockerManager
from .sandbox.security import SecurityPolicy

# Core module
from .core.config import Config
from .core import NanoClaw

# Task module
from .task import Task, TaskStatus, TaskPriority, TaskScheduler, TaskExecutor

# Utils module
from .utils.helpers import Helpers

__all__ = [
    # API
    "api_router",
    "setup_middleware",
    # Agent
    "AgentManager",
    "Agent",
    "AgentCommunication",
    "AgentLifecycleManager",
    "AgentStatus",
    "AgentMemory",
    "AgentTool",
    # Tools
    "BaseTool",
    "ToolRegistry",
    "ToolExecutor",
    "FunctionTool",
    "tool",
    "get_global_registry",
    "CodeInterpreter",
    "ExecutionTimeoutError",
    "ExecutionMemoryError",
    "FileSearchTool",
    "FileIndexer",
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
    "ExecutionLog",
    "get_default_executor",
    "DuplicateToolError",
    "ToolNotFoundError",
    # MCP
    "MCPRequest",
    "MCPResponse",
    "MCPError",
    "MCPHandler",
    # Skill - Base
    "Skill",
    "FileSkill",
    "SkillMetadata",
    # Skill - Parser
    "SkillParser",
    "SkillDefinition",
    # Skill - Loader
    "SkillLoader",
    "SkillInfo",
    "ValidationError",
    # Skill - Provider
    "FileAgentSkillsProvider",
    "DisclosurePhase",
    "ToolDefinition",
    # Skill - Registry & Executor
    "SkillRegistry",
    "SkillExecutor",
    # Workflow
    "WorkflowExecutor",
    "SyncWorkflowExecutor",
    "AsyncWorkflowExecutor",
    "WorkflowParser",
    "WorkflowManager",
    # Model
    "OpenAIClient",
    "ResponseCache",
    # Observability
    "Tracing",
    "Metrics",
    "Logging",
    "trace",
    "monitor",
    "log",
    # Sandbox
    "DockerManager",
    "SecurityPolicy",
    # Core
    "Config",
    "NanoClaw",
    # Task
    "Task",
    "TaskStatus",
    "TaskPriority",
    "TaskScheduler",
    "TaskExecutor",
    # Utils
    "Helpers"
]
