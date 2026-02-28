"""Observability module for NanoClaw

This module provides OpenTelemetry integration including:
- Distributed tracing (Tracing)
- Metrics collection (Metrics)
- Logging with trace context (Logging)
- Decorators for observability injection (trace, monitor, log)
- Configuration management (ObservabilityConfig, load_config, init_from_config)
"""

from .tracing import Tracing
from .metrics import Metrics
from .logging import Logging
from .decorators import ObservabilityDecorators, trace, monitor, log
from .config import ObservabilityConfig, load_config, init_from_config

__all__ = [
    "Tracing",
    "Metrics", 
    "Logging",
    "ObservabilityDecorators",
    "trace",
    "monitor",
    "log",
    "ObservabilityConfig",
    "load_config",
    "init_from_config",
]

__version__ = "0.1.0"
