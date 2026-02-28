"""Observability decorators"""

import asyncio
import functools
import time
from typing import Any, Callable, Dict, Optional, TypeVar, Union

from .tracing import Tracing
from .metrics import Metrics
from .logging import Logging

F = TypeVar('F', bound=Callable[..., Any])


class ObservabilityDecorators:
    """Observability decorators class providing tracing, metrics, and logging capabilities."""

    def __init__(self) -> None:
        """Initialize ObservabilityDecorators."""
        self.tracing = Tracing()
        self.metrics = Metrics()
        self.logging = Logging()
        self.counter = self.metrics.create_counter(
            name="function_calls",
            description="Number of function calls"
        )
        self.histogram = self.metrics.create_histogram(
            name="function_duration",
            description="Function execution duration"
        )

    def trace(
        self,
        name: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None
    ) -> Callable[[F], F]:
        """Trace decorator for adding spans to functions.

        Args:
            name: Optional custom span name. Defaults to function name.
            attributes: Optional dictionary of custom span attributes.

        Returns:
            Decorated function with tracing capability.

        Example:
            @trace(name="my_span", attributes={"key": "value"})
            async def my_function():
                pass
        """
        def decorator(func: F) -> F:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                span_name = name or func.__name__
                with self.tracing.start_span(span_name) as span:
                    if attributes:
                        for key, value in attributes.items():
                            self.tracing.add_attribute(span, key, value)
                    try:
                        result = func(*args, **kwargs)
                        return result
                    except Exception as e:
                        self.tracing.add_event(span, "error", {"error": str(e)})
                        raise

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                span_name = name or func.__name__
                with self.tracing.start_span(span_name) as span:
                    if attributes:
                        for key, value in attributes.items():
                            self.tracing.add_attribute(span, key, value)
                    try:
                        result = await func(*args, **kwargs)
                        return result
                    except Exception as e:
                        self.tracing.add_event(span, "error", {"error": str(e)})
                        raise

            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            return wrapper  # type: ignore
        return decorator

    def monitor(
        self,
        name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> Callable[[F], F]:
        """Monitor decorator for recording function metrics.

        Args:
            name: Optional custom metric name. Defaults to function name.
            tags: Optional dictionary of custom metric tags.

        Returns:
            Decorated function with metrics recording capability.

        Example:
            @monitor(name="my_func", tags={"service": "api"})
            async def my_function():
                pass
        """
        def decorator(func: F) -> F:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                function_name = name or func.__name__
                metric_tags = {"function": function_name}
                if tags:
                    metric_tags.update(tags)

                self.counter.add(1, metric_tags)
                start_time = time.time()

                try:
                    result = func(*args, **kwargs)
                    duration = time.time() - start_time
                    self.histogram.record(duration, metric_tags)
                    return result
                except Exception as e:
                    self.logging.error(f"Error in {function_name}: {str(e)}")
                    raise

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                function_name = name or func.__name__
                metric_tags = {"function": function_name}
                if tags:
                    metric_tags.update(tags)

                self.counter.add(1, metric_tags)
                start_time = time.time()

                try:
                    result = await func(*args, **kwargs)
                    duration = time.time() - start_time
                    self.histogram.record(duration, metric_tags)
                    return result
                except Exception as e:
                    self.logging.error(f"Error in {function_name}: {str(e)}")
                    raise

            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            return wrapper  # type: ignore
        return decorator

    def log(
        self,
        level: str = "info",
        name: Optional[str] = None,
        log_args: bool = False,
        log_result: bool = False
    ) -> Callable[[F], F]:
        """Log decorator for logging function calls.

        Args:
            level: Log level (debug, info, warning, error). Defaults to "info".
            name: Optional custom log name. Defaults to function name.
            log_args: Whether to log function arguments. Defaults to False.
            log_result: Whether to log function return value. Defaults to False.

        Returns:
            Decorated function with logging capability.

        Example:
            @log(name="my_func", log_args=True, log_result=True)
            async def my_function(arg1, arg2):
                pass
        """
        def decorator(func: F) -> F:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                function_name = name or func.__name__
                log_method = getattr(self.logging, level)

                if log_args:
                    args_repr = repr(args) if args else "()"
                    kwargs_repr = repr(kwargs) if kwargs else "{}"
                    log_method(f"Starting {function_name} with args={args_repr}, kwargs={kwargs_repr}")
                else:
                    log_method(f"Starting {function_name}")

                try:
                    result = func(*args, **kwargs)

                    if log_result:
                        log_method(f"Completed {function_name} with result={result}")
                    else:
                        log_method(f"Completed {function_name}")

                    return result
                except Exception as e:
                    self.logging.error(f"Error in {function_name}: {str(e)}")
                    raise

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                function_name = name or func.__name__
                log_method = getattr(self.logging, level)

                if log_args:
                    args_repr = repr(args) if args else "()"
                    kwargs_repr = repr(kwargs) if kwargs else "{}"
                    log_method(f"Starting {function_name} with args={args_repr}, kwargs={kwargs_repr}")
                else:
                    log_method(f"Starting {function_name}")

                try:
                    result = await func(*args, **kwargs)

                    if log_result:
                        log_method(f"Completed {function_name} with result={result}")
                    else:
                        log_method(f"Completed {function_name}")

                    return result
                except Exception as e:
                    self.logging.error(f"Error in {function_name}: {str(e)}")
                    raise

            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            return wrapper  # type: ignore
        return decorator


decorators = ObservabilityDecorators()

trace = decorators.trace
monitor = decorators.monitor
log = decorators.log
