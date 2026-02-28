"""Distributed tracing"""

import os
import logging
from typing import Dict, Any, Optional

import opentelemetry
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor
from opentelemetry.trace import Span

logger = logging.getLogger(__name__)


class Tracing:
    """Tracing class"""

    def __init__(self):
        """Initialize Tracing"""
        self.tracer = trace.get_tracer(__name__)
        self._provider: Optional[TracerProvider] = None

    @property
    def provider(self) -> Optional[TracerProvider]:
        """Get the tracer provider."""
        return self._provider

    def _ensure_provider(self) -> TracerProvider:
        """Ensure a tracer provider exists."""
        if self._provider is None:
            self._provider = TracerProvider()
            trace.set_tracer_provider(self._provider)
            self.tracer = trace.get_tracer(__name__)
        return self._provider

    def init_otlp_exporter(self, endpoint: str = None, insecure: bool = True) -> bool:
        """Initialize OTLP exporter for tracing data export.

        Args:
            endpoint: The OTLP endpoint URL. Defaults to environment variable
                     OTEL_EXPORTER_OTLP_ENDPOINT or "http://localhost:4317".
            insecure: Whether to use insecure (HTTP) connection. Defaults to True.

        Returns:
            True if initialization was successful, False otherwise.
        """
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            if endpoint is None:
                endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

            if not endpoint.startswith("http"):
                if insecure:
                    endpoint = f"http://{endpoint}"
                else:
                    endpoint = f"https://{endpoint}"

            exporter = OTLPSpanExporter(endpoint=endpoint, insecure=insecure)
            processor = BatchSpanProcessor(exporter)
            self._ensure_provider().add_span_processor(processor)
            logger.info(f"OTLP tracing exporter initialized with endpoint: {endpoint}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize OTLP exporter: {e}")
            return False

    def init_console_exporter(self) -> bool:
        """Initialize console exporter for tracing data export.

        Outputs trace data to console using ConsoleSpanExporter.

        Returns:
            True if initialization was successful, False otherwise.
        """
        try:
            from opentelemetry.sdk.trace.export import ConsoleSpanExporter

            exporter = ConsoleSpanExporter()
            processor = SimpleSpanProcessor(exporter)
            self._ensure_provider().add_span_processor(processor)
            logger.info("Console tracing exporter initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize console exporter: {e}")
            return False

    def init_jaeger_exporter(
        self,
        endpoint: str = None,
        agent_host: str = None,
        agent_port: int = None,
    ) -> bool:
        """Initialize Jaeger exporter for tracing data export.

        Args:
            endpoint: The Jaeger collector endpoint URL.
                     Format: "http://hostname:14250/api/traces"
            agent_host: The Jaeger agent host. Defaults to "localhost".
            agent_port: The Jaeger agent port. Defaults to 6831.

        Returns:
            True if initialization was successful, False otherwise.
        """
        try:
            from opentelemetry.exporter.jaeger.thrift import JaegerExporter

            if agent_host is None:
                agent_host = os.environ.get("JAEGER_AGENT_HOST", "localhost")
            if agent_port is None:
                agent_port = int(os.environ.get("JAEGER_AGENT_PORT", "6831"))

            exporter = JaegerExporter(
                agent_host_name=agent_host,
                agent_port=agent_port,
                collector_endpoint=endpoint,
            )
            processor = BatchSpanProcessor(exporter)
            self._ensure_provider().add_span_processor(processor)
            logger.info(f"Jaeger tracing exporter initialized (agent: {agent_host}:{agent_port})")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Jaeger exporter: {e}")
            return False

    def configure(self, config: dict) -> bool:
        """Configure multiple exporters via dictionary.

        Args:
            config: Dictionary with exporter configurations.
                   Supported keys: "otlp", "console", "jaeger"
                   Each value should be a dict with appropriate parameters.

        Returns:
            True if at least one exporter was initialized successfully.
        """
        if not config:
            logger.warning("No tracing configuration provided")
            return False

        success = False

        otlp_config = config.get("otlp")
        if otlp_config:
            endpoint = otlp_config.get("endpoint")
            insecure = otlp_config.get("insecure", True)
            if self.init_otlp_exporter(endpoint=endpoint, insecure=insecure):
                success = True

        console_config = config.get("console")
        if console_config:
            if self.init_console_exporter():
                success = True

        jaeger_config = config.get("jaeger")
        if jaeger_config:
            endpoint = jaeger_config.get("endpoint")
            agent_host = jaeger_config.get("agent_host")
            agent_port = jaeger_config.get("agent_port")
            if self.init_jaeger_exporter(
                endpoint=endpoint,
                agent_host=agent_host,
                agent_port=agent_port,
            ):
                success = True

        return success

    def start_span(self, name: str) -> Span:
        """Start a span."""
        return self.tracer.start_as_current_span(name)

    def add_attribute(self, span: Span, key: str, value: str):
        """Add attribute to span."""
        span.set_attribute(key, value)

    def add_event(self, span: Span, name: str, attributes: dict = None):
        """Add event to span."""
        span.add_event(name, attributes)

    def end_span(self, span: Span):
        """End a span."""
        span.end()