"""Tool executor for running tools with caching and logging"""

import asyncio
import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union
from datetime import datetime, timedelta

from .base import BaseTool
from .registry import ToolRegistry
from .decorator import get_global_registry


logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of tool execution"""
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float = 0.0
    tool_name: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    cached: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "result": self.result,
            "error": self.error,
            "execution_time": self.execution_time,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "timestamp": self.timestamp.isoformat(),
            "cached": self.cached
        }


class CacheEntry:
    """Cache entry for tool execution results"""

    def __init__(self, result: ExecutionResult, ttl_seconds: Optional[int] = None):
        self.result = result
        self.created_at = datetime.now()
        self.ttl_seconds = ttl_seconds

    def is_expired(self) -> bool:
        """Check if entry has expired"""
        if self.ttl_seconds is None:
            return False
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl_seconds)


class ExecutionLog:
    """Log of tool executions"""

    def __init__(self, max_entries: int = 1000):
        self._logs: List[ExecutionResult] = []
        self._max_entries = max_entries

    def add(self, result: ExecutionResult) -> None:
        """Add execution result to log"""
        self._logs.append(result)
        if len(self._logs) > self._max_entries:
            self._logs = self._logs[-self._max_entries:]

    def get_recent(self, limit: int = 10) -> List[ExecutionResult]:
        """Get recent execution results"""
        return self._logs[-limit:]

    def get_by_tool(self, tool_name: str) -> List[ExecutionResult]:
        """Get execution results for a specific tool"""
        return [log for log in self._logs if log.tool_name == tool_name]

    def get_failed(self) -> List[ExecutionResult]:
        """Get failed execution results"""
        return [log for log in self._logs if not log.success]

    def clear(self) -> None:
        """Clear all logs"""
        self._logs.clear()

    def __len__(self) -> int:
        return len(self._logs)


class ToolExecutor:
    """Executor for running tools with caching and logging support"""

    def __init__(
        self,
        registry: Optional[ToolRegistry] = None,
        enable_cache: bool = True,
        cache_ttl: Optional[int] = 300,
        enable_logging: bool = True,
        max_log_entries: int = 1000
    ):
        self._registry = registry or get_global_registry()
        self._enable_cache = enable_cache
        self._cache_ttl = cache_ttl
        self._cache: Dict[str, CacheEntry] = {}
        self._enable_logging = enable_logging
        self._execution_log = ExecutionLog(max_log_entries)

    @property
    def registry(self) -> ToolRegistry:
        """Get the tool registry"""
        return self._registry

    @property
    def cache_enabled(self) -> bool:
        """Check if caching is enabled"""
        return self._enable_cache

    @property
    def log(self) -> ExecutionLog:
        """Get execution log"""
        return self._execution_log

    def _generate_cache_key(self, tool_name: str, parameters: Dict[str, Any]) -> str:
        """Generate cache key from tool name and parameters"""
        param_str = json.dumps(parameters, sort_keys=True, default=str)
        key_str = f"{tool_name}:{param_str}"
        return hashlib.sha256(key_str.encode()).hexdigest()

    def _get_from_cache(self, cache_key: str) -> Optional[ExecutionResult]:
        """Get result from cache"""
        if not self._enable_cache:
            return None

        entry = self._cache.get(cache_key)
        if entry is None:
            return None

        if entry.is_expired():
            del self._cache[cache_key]
            return None

        cached_result = entry.result
        cached_result.cached = True
        logger.debug(f"Cache hit for key: {cache_key[:16]}...")
        return cached_result

    def _save_to_cache(self, cache_key: str, result: ExecutionResult) -> None:
        """Save result to cache"""
        if not self._enable_cache:
            return

        self._cache[cache_key] = CacheEntry(result, self._cache_ttl)
        logger.debug(f"Cached result for key: {cache_key[:16]}...")

    def execute(
        self,
        tool_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        use_cache: Optional[bool] = None,
        **kwargs
    ) -> ExecutionResult:
        """Execute a tool synchronously"""
        parameters = parameters or {}

        tool = self._registry.get(tool_name)
        if tool is None:
            result = ExecutionResult(
                success=False,
                result=None,
                error=f"Tool '{tool_name}' not found",
                tool_name=tool_name,
                parameters=parameters
            )
            self._execution_log.add(result)
            return result

        cache_key = self._generate_cache_key(tool_name, parameters)
        should_cache = use_cache if use_cache is not None else self._enable_cache

        if should_cache:
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                return cached_result

        start_time = time.time()

        try:
            logger.info(f"Executing tool: {tool_name} with params: {parameters}")
            result_data = tool.execute(**parameters, **kwargs)

            result = ExecutionResult(
                success=True,
                result=result_data,
                execution_time=time.time() - start_time,
                tool_name=tool_name,
                parameters=parameters
            )

            if should_cache:
                self._save_to_cache(cache_key, result)

        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name} - {str(e)}")
            result = ExecutionResult(
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time,
                tool_name=tool_name,
                parameters=parameters
            )

        if self._enable_logging:
            self._execution_log.add(result)

        return result

    async def execute_async(
        self,
        tool_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        use_cache: Optional[bool] = None,
        **kwargs
    ) -> ExecutionResult:
        """Execute a tool asynchronously"""
        parameters = parameters or {}

        tool = self._registry.get(tool_name)
        if tool is None:
            result = ExecutionResult(
                success=False,
                result=None,
                error=f"Tool '{tool_name}' not found",
                tool_name=tool_name,
                parameters=parameters
            )
            self._execution_log.add(result)
            return result

        cache_key = self._generate_cache_key(tool_name, parameters)
        should_cache = use_cache if use_cache is not None else self._enable_cache

        if should_cache:
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                return cached_result

        start_time = time.time()

        try:
            logger.info(f"Executing tool (async): {tool_name} with params: {parameters}")

            loop = asyncio.get_event_loop()
            result_data = await loop.run_in_executor(
                None,
                lambda: tool.execute(**parameters, **kwargs)
            )

            result = ExecutionResult(
                success=True,
                result=result_data,
                execution_time=time.time() - start_time,
                tool_name=tool_name,
                parameters=parameters
            )

            if should_cache:
                self._save_to_cache(cache_key, result)

        except Exception as e:
            logger.error(f"Tool execution failed (async): {tool_name} - {str(e)}")
            result = ExecutionResult(
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time,
                tool_name=tool_name,
                parameters=parameters
            )

        if self._enable_logging:
            self._execution_log.add(result)

        return result

    def execute_many(
        self,
        requests: List[Dict[str, Any]],
        parallel: bool = False
    ) -> List[ExecutionResult]:
        """Execute multiple tool requests"""
        if parallel:
            loop = asyncio.get_event_loop()
            tasks = [
                self.execute_async(
                    req.get("tool_name"),
                    req.get("parameters"),
                    req.get("use_cache")
                )
                for req in requests
            ]
            return loop.run_until_complete(asyncio.gather(*tasks))
        else:
            return [
                self.execute(
                    req.get("tool_name"),
                    req.get("parameters"),
                    req.get("use_cache")
                )
                for req in requests
            ]

    def clear_cache(self, tool_name: Optional[str] = None) -> int:
        """Clear cache for a specific tool or all tools"""
        if tool_name is None:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cleared all {count} cache entries")
            return count

        keys_to_remove = []
        for key, entry in self._cache.items():
            if entry.result.tool_name == tool_name:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self._cache[key]

        logger.info(f"Cleared {len(keys_to_remove)} cache entries for tool: {tool_name}")
        return len(keys_to_remove)

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_entries = len(self._cache)
        expired_entries = sum(1 for entry in self._cache.values() if entry.is_expired())

        tool_counts: Dict[str, int] = {}
        for entry in self._cache.values():
            tool_name = entry.result.tool_name
            tool_counts[tool_name] = tool_counts.get(tool_name, 0) + 1

        return {
            "total_entries": total_entries,
            "expired_entries": expired_entries,
            "active_entries": total_entries - expired_entries,
            "entries_by_tool": tool_counts,
            "cache_enabled": self._enable_cache,
            "cache_ttl": self._cache_ttl
        }

    def enable_cache(self) -> None:
        """Enable caching"""
        self._enable_cache = True

    def disable_cache(self) -> None:
        """Disable caching"""
        self._enable_cache = False

    def enable_logging(self) -> None:
        """Enable execution logging"""
        self._enable_logging = True

    def disable_logging(self) -> None:
        """Disable execution logging"""
        self._enable_logging = False


def get_default_executor() -> ToolExecutor:
    """Get the default tool executor instance"""
    global _default_executor

    if _default_executor is None:
        _default_executor = ToolExecutor()

    return _default_executor


_default_executor: Optional[ToolExecutor] = None
