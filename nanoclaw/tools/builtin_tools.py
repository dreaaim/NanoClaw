"""Built-in tools for NanoClaw"""

import re
import subprocess
import json
import ast
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass

import httpx

from .base import BaseTool
from .registry import ToolRegistry
from .decorator import get_global_registry


DANGEROUS_PATTERNS = [
    r"rm\s+-rf",
    r"rmdir",
    r"del\s+/[fqs]",
    r"format\s+",
    r"mkfs",
    r"dd\s+if=",
    r">\s*/dev/",
    r"shutdown",
    r"reboot",
    r"poweroff",
    r"init\s+0",
    r"init\s+6",
    r"halt",
    r"pkill\s+-9",
    r"kill\s+-9",
    r"fork\(\)",
    r":\(\)\{",  
    r"chmod\s+777",
    r"chown\s+-R",
]


@dataclass
class ExecResult:
    """Execution result data class"""
    stdout: str
    stderr: str
    returncode: int
    success: bool


class ExecTool(BaseTool):
    """Execute shell commands"""

    def __init__(
        self,
        timeout: int = 30,
        allowed_commands: Optional[List[str]] = None,
        forbidden_patterns: Optional[List[str]] = None,
        **kwargs
    ):
        super().__init__(
            name="exec",
            description="Execute shell commands and return the output. Supports timeout, working directory, and captures stdout/stderr.",
            category="system"
        )
        self._timeout = timeout
        self._allowed_commands = allowed_commands or []
        self._forbidden_patterns = forbidden_patterns or DANGEROUS_PATTERNS

    def _is_command_safe(self, command: str) -> tuple[bool, str]:
        """Check if command is safe to execute"""
        command_lower = command.lower()

        if self._allowed_commands:
            allowed = any(cmd in command_lower for cmd in self._allowed_commands)
            if not allowed:
                return False, f"Command not in allowed list: {self._allowed_commands}"

        for pattern in self._forbidden_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False, f"Command contains forbidden pattern: {pattern}"

        return True, ""

    def execute(
        self,
        command: str,
        timeout: Optional[int] = None,
        cwd: Optional[str] = None,
        capture_output: bool = True,
        shell: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute shell command"""
        is_safe, error_msg = self._is_command_safe(command)
        if not is_safe:
            return {
                "success": False,
                "error": error_msg,
                "stdout": "",
                "stderr": error_msg,
                "returncode": 1,
                "execution_time": 0
            }

        import time
        start_time = time.time()

        try:
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=capture_output,
                timeout=timeout or self._timeout,
                cwd=cwd,
                text=True
            )
            execution_time = time.time() - start_time

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout or "",
                "stderr": result.stderr or "",
                "returncode": result.returncode,
                "execution_time": execution_time
            }
        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": f"Command timed out after {timeout or self._timeout} seconds",
                "stdout": "",
                "stderr": "Timeout",
                "returncode": -1,
                "execution_time": execution_time
            }
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": str(e),
                "returncode": -1,
                "execution_time": execution_time
            }

    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The shell command to execute"
                        },
                        "timeout": {
                            "type": "integer",
                            "description": "Timeout in seconds (default: 30)",
                            "default": self._timeout
                        },
                        "cwd": {
                            "type": "string",
                            "description": "Working directory for command execution"
                        },
                        "shell": {
                            "type": "boolean",
                            "description": "Whether to execute through shell",
                            "default": True
                        }
                    },
                    "required": ["command"]
                }
            }
        }


class HTTPRequestTool(BaseTool):
    """HTTP request tool supporting GET/POST/PUT/DELETE"""

    def __init__(
        self,
        default_timeout: int = 30,
        max_response_size: int = 10 * 1024 * 1024,
        **kwargs
    ):
        super().__init__(
            name="http_request",
            description="Make HTTP requests (GET, POST, PUT, DELETE). Supports custom headers, JSON body, and response parsing.",
            category="network"
        )
        self._default_timeout = default_timeout
        self._max_response_size = max_response_size

    def execute(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        data: Optional[Union[str, Dict[str, Any]]] = None,
        params: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute HTTP request"""
        import time
        start_time = time.time()

        try:
            request_headers = headers or {}
            if "User-Agent" not in request_headers:
                request_headers["User-Agent"] = "NanoClaw/1.0"

            timeout_val = timeout or self._default_timeout

            with httpx.Client(timeout=timeout_val) as client:
                response = client.request(
                    method=method.upper(),
                    url=url,
                    headers=request_headers,
                    json=json,
                    data=data,
                    params=params
                )

                execution_time = time.time() - start_time

                content_type = response.headers.get("content-type", "")
                response_body = ""

                if "application/json" in content_type:
                    try:
                        response_body = response.json()
                    except Exception:
                        response_body = response.text[:self._max_response_size]
                else:
                    response_body = response.text[:self._max_response_size]

                return {
                    "success": True,
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response_body,
                    "execution_time": execution_time,
                    "url": str(response.url)
                }

        except httpx.TimeoutException:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": f"Request timed out after {timeout_val} seconds",
                "status_code": 0,
                "headers": {},
                "body": "",
                "execution_time": execution_time,
                "url": url
            }
        except httpx.HTTPError as e:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "status_code": 0,
                "headers": {},
                "body": "",
                "execution_time": execution_time,
                "url": url
            }
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "status_code": 0,
                "headers": {},
                "body": "",
                "execution_time": execution_time,
                "url": url
            }

    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "The URL to request"
                        },
                        "method": {
                            "type": "string",
                            "description": "HTTP method",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
                            "default": "GET"
                        },
                        "headers": {
                            "type": "object",
                            "description": "HTTP headers as key-value pairs",
                            "additionalProperties": {"type": "string"}
                        },
                        "json": {
                            "type": "object",
                            "description": "JSON body for request"
                        },
                        "data": {
                            "type": "string",
                            "description": "Request body (string or object)"
                        },
                        "params": {
                            "type": "object",
                            "description": "URL query parameters",
                            "additionalProperties": {"type": "string"}
                        },
                        "timeout": {
                            "type": "integer",
                            "description": "Request timeout in seconds",
                            "default": self._default_timeout
                        }
                    },
                    "required": ["url", "method"]
                }
            }
        }


class CalculatorTool(BaseTool):
    """Calculator tool for mathematical expressions"""

    SAFE_OPERATORS = {
        ast.Add: lambda a, b: a + b,
        ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b if b != 0 else float('inf'),
        ast.Pow: lambda a, b: a ** b,
        ast.Mod: lambda a, b: a % b if b != 0 else float('nan'),
        ast.FloorDiv: lambda a, b: a // b if b != 0 else float('inf'),
        ast.USub: lambda a: -a,
        ast.UAdd: lambda a: +a,
    }

    SAFE_FUNCTIONS = {
        'abs': abs,
        'min': min,
        'max': max,
        'pow': pow,
        'round': round,
        'sqrt': lambda x: x ** 0.5,
        'sin': lambda x: __import__('math').sin(x),
        'cos': lambda x: __import__('math').cos(x),
        'tan': lambda x: __import__('math').tan(x),
        'log': lambda x: __import__('math').log(x),
        'log10': lambda x: __import__('math').log10(x),
        'log2': lambda x: __import__('math').log2(x),
        'exp': lambda x: __import__('math').exp(x),
        'floor': lambda x: __import__('math').floor(x),
        'ceil': lambda x: __import__('math').ceil(x),
        'pi': lambda: __import__('math').pi,
        'e': lambda: __import__('math').e,
    }

    def __init__(self, **kwargs):
        super().__init__(
            name="calculator",
            description="Evaluate mathematical expressions. Supports basic operations (+, -, *, /, **, %), and common math functions.",
            category="utility"
        )

    def _eval_node(self, node: ast.AST) -> Any:
        """Safely evaluate an AST node"""
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            op_type = type(node.op)
            if op_type in self.SAFE_OPERATORS:
                return self.SAFE_OPERATORS[op_type](left, right)
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        elif isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand)
            op_type = type(node.op)
            if op_type in self.SAFE_OPERATORS:
                return self.SAFE_OPERATORS[op_type](operand)
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        elif isinstance(node, ast.Call):
            func_name = node.func.id if isinstance(node.func, ast.Name) else None
            if func_name in self.SAFE_FUNCTIONS:
                args = [self._eval_node(arg) for arg in node.args]
                return self.SAFE_FUNCTIONS[func_name](*args)
            raise ValueError(f"Unsupported function: {func_name}")
        elif isinstance(node, ast.Name):
            if node.id in self.SAFE_FUNCTIONS:
                return self.SAFE_FUNCTIONS[node.id]()
            raise ValueError(f"Unknown name: {node.id}")
        else:
            raise ValueError(f"Unsupported AST node: {type(node).__name__}")

    def execute(
        self,
        expression: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Evaluate mathematical expression"""
        import time
        start_time = time.time()

        try:
            expression = expression.strip()
            if not expression:
                return {
                    "success": False,
                    "error": "Empty expression",
                    "result": None,
                    "expression": expression,
                    "execution_time": 0
                }

            try:
                result = eval(expression, {"__builtins__": {}}, self.SAFE_FUNCTIONS)
            except SyntaxError:
                tree = ast.parse(expression, mode='eval')
                result = self._eval_node(tree.body)

            execution_time = time.time() - start_time

            if isinstance(result, complex):
                return {
                    "success": False,
                    "error": "Complex numbers not supported",
                    "result": None,
                    "expression": expression,
                    "execution_time": execution_time
                }

            return {
                "success": True,
                "result": result,
                "expression": expression,
                "execution_time": execution_time
            }

        except ZeroDivisionError:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": "Division by zero",
                "result": None,
                "expression": expression,
                "execution_time": execution_time
            }
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "result": None,
                "expression": expression,
                "execution_time": execution_time
            }

    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Mathematical expression to evaluate (e.g., '2 + 2', 'sqrt(16)', 'pow(2, 8)')"
                        }
                    },
                    "required": ["expression"]
                }
            }
        }


def register_builtin_tools(registry: Optional[ToolRegistry] = None) -> List[BaseTool]:
    """Register all built-in tools to the global registry"""
    tools = [
        ExecTool(),
        HTTPRequestTool(),
        CalculatorTool()
    ]

    target_registry = registry or get_global_registry()

    for tool in tools:
        target_registry.register(tool)

    return tools


def get_builtin_tools() -> Dict[str, BaseTool]:
    """Get all built-in tools as a dictionary"""
    registry = get_global_registry()
    return {tool.name: tool for tool in registry.list_all() if tool.category in ("system", "network", "utility")}
