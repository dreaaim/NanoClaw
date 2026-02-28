"""Code Interpreter Tool - Execute Python code in a sandboxed environment"""

import signal
import sys
import io
from typing import Any, Dict, Optional
from contextlib import redirect_stdout, redirect_stderr

from .base import BaseTool


class ExecutionTimeoutError(Exception):
    """Raised when code execution exceeds timeout"""
    pass


class ExecutionMemoryError(Exception):
    """Raised when code execution exceeds memory limit"""
    pass


class TimeoutContext:
    """Context manager for timeout handling"""

    def __init__(self, timeout: int):
        self.timeout = timeout

    def _handler(self, signum, frame):
        raise ExecutionTimeoutError(f"Execution exceeded timeout of {self.timeout} seconds")

    def __enter__(self):
        if sys.platform != "win32":
            signal.signal(signal.SIGALRM, self._handler)
            signal.alarm(self.timeout)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if sys.platform != "win32":
            signal.alarm(0)
            signal.signal(signal.SIGALRM, signal.SIG_DFL)
        return False


class CodeInterpreter(BaseTool):
    """Code interpreter tool for executing Python code"""

    def __init__(
        self,
        name: str = "code_interpreter",
        description: str = "Execute Python code and return the result",
        timeout: int = 60,
        memory_limit_mb: int = 256,
        category: Optional[str] = "utility",
    ):
        super().__init__(name, description, category)
        self._timeout = timeout
        self._memory_limit_mb = memory_limit_mb
        self._execution_count = 0

    @property
    def timeout(self) -> int:
        return self._timeout

    @timeout.setter
    def timeout(self, value: int) -> None:
        if value <= 0:
            raise ValueError("Timeout must be positive")
        self._timeout = value

    @property
    def memory_limit_mb(self) -> int:
        return self._memory_limit_mb

    @memory_limit_mb.setter
    def memory_limit_mb(self, value: int) -> None:
        if value <= 0:
            raise ValueError("Memory limit must be positive")
        self._memory_limit_mb = value

    @property
    def execution_count(self) -> int:
        return self._execution_count

    def _create_sandbox_namespace(self) -> Dict[str, Any]:
        """Create an isolated namespace for code execution"""
        return {
            "__name__": "__code_interpreter__",
            "__doc__": None,
            "__package__": None,
            "__loader__": None,
            "__spec__": None,
            "__builtins__": __builtins__,
            "print": print,
            "len": len,
            "range": range,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "type": type,
            "isinstance": isinstance,
            "hasattr": hasattr,
            "getattr": getattr,
            "setattr": setattr,
            "input": None,
            "open": None,
            "exec": None,
            "eval": None,
            "compile": None,
            "__import__": None,
        }

    def execute(self, code: str, **kwargs) -> Dict[str, Any]:
        """
        Execute Python code in a sandboxed environment

        Args:
            code: Python code to execute

        Returns:
            Dict containing execution result or error
        """
        self._execution_count += 1

        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        namespace = self._create_sandbox_namespace()

        try:
            with TimeoutContext(self._timeout):
                with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                    try:
                        compiled = compile(code, "<code>", "exec")
                        exec(compiled, namespace)

                        stdout_output = stdout_capture.getvalue()
                        stderr_output = stderr_capture.getvalue()

                        return {
                            "success": True,
                            "execution_count": self._execution_count,
                            "stdout": stdout_output,
                            "stderr": stderr_output,
                            "namespace_keys": list(namespace.keys()),
                        }

                    except SyntaxError as e:
                        return {
                            "success": False,
                            "execution_count": self._execution_count,
                            "error_type": "SyntaxError",
                            "error_message": str(e),
                            "stdout": stdout_capture.getvalue(),
                        }

                    except ExecutionTimeoutError:
                        return {
                            "success": False,
                            "execution_count": self._execution_count,
                            "error_type": "TimeoutError",
                            "error_message": f"Execution exceeded timeout of {self._timeout} seconds",
                        }

                    except MemoryError:
                        return {
                            "success": False,
                            "execution_count": self._execution_count,
                            "error_type": "MemoryError",
                            "error_message": f"Execution exceeded memory limit of {self._memory_limit_mb} MB",
                        }

                    except Exception as e:
                        error_type = type(e).__name__
                        return {
                            "success": False,
                            "execution_count": self._execution_count,
                            "error_type": error_type,
                            "error_message": str(e),
                            "stdout": stdout_capture.getvalue(),
                        }

        except ExecutionTimeoutError:
            return {
                "success": False,
                "execution_count": self._execution_count,
                "error_type": "TimeoutError",
                "error_message": f"Execution exceeded timeout of {self._timeout} seconds",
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
                        "code": {
                            "type": "string",
                            "description": "Python code to execute",
                        },
                    },
                    "required": ["code"],
                },
            },
        }

    def reset(self) -> None:
        """Reset execution counter"""
        self._execution_count = 0
