"""Logging integration"""

import logging
import structlog

try:
    from opentelemetry import trace
    from opentelemetry.trace import StatusCode
    OPENTELEMETRY_AVAILABLE = True
except ImportError:
    OPENTELEMETRY_AVAILABLE = False
    trace = None
    StatusCode = None

class Logging:
    """Logging class"""

    def __init__(self):
        """Initialize Logging"""
        # 配置结构化日志
        structlog.configure(
            processors=[
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        self.logger = structlog.get_logger()

    def get_current_trace_id(self) -> str | None:
        """Get the current active trace_id from OpenTelemetry context.

        Returns:
            The trace_id as a hexadecimal string, or None if no active trace.
        """
        if not OPENTELEMETRY_AVAILABLE:
            return None

        try:
            current_span = trace.get_current_span()
            if current_span is not None:
                context = current_span.get_span_context()
                if context.trace_id != 0:
                    return format(context.trace_id, '032x')
        except Exception:
            pass

        return None

    def get_current_span_id(self) -> str | None:
        """Get the current active span_id from OpenTelemetry context.

        Returns:
            The span_id as a hexadecimal string, or None if no active span.
        """
        if not OPENTELEMETRY_AVAILABLE:
            return None

        try:
            current_span = trace.get_current_span()
            if current_span is not None:
                context = current_span.get_span_context()
                if context.span_id != 0:
                    return format(context.span_id, '016x')
        except Exception:
            pass

        return None

    def _add_trace_context(self, kwargs: dict) -> dict:
        """Add trace context (trace_id and span_id) to log kwargs.

        Args:
            kwargs: The keyword arguments for the log message.

        Returns:
            Updated kwargs with trace_id and span_id if available.
        """
        trace_id = self.get_current_trace_id()
        span_id = self.get_current_span_id()

        if trace_id is not None:
            kwargs['trace_id'] = trace_id
        if span_id is not None:
            kwargs['span_id'] = span_id

        return kwargs

    def get_logger(self, name: str = None):
        """Get logger"""
        if name:
            return self.logger.bind(component=name)
        return self.logger

    def debug(self, message: str, **kwargs):
        """Debug log"""
        self._add_trace_context(kwargs)
        self.logger.debug(message, **kwargs)

    def info(self, message: str, **kwargs):
        """Info log"""
        self._add_trace_context(kwargs)
        self.logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs):
        """Warning log"""
        self._add_trace_context(kwargs)
        self.logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs):
        """Error log"""
        self._add_trace_context(kwargs)
        self.logger.error(message, **kwargs)

    def critical(self, message: str, **kwargs):
        """Critical log"""
        self._add_trace_context(kwargs)
        self.logger.critical(message, **kwargs)