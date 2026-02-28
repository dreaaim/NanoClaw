"""Metrics collection"""

import os
import logging
from typing import Dict, Any

from opentelemetry import metrics
from opentelemetry.metrics import Counter, Histogram
from opentelemetry.sdk.metrics import UpDownCounter

try:
    from opentelemetry.metrics import Gauge
except ImportError:
    Gauge = None

try:
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    OTLP_AVAILABLE = True
except ImportError:
    OTLP_AVAILABLE = False

try:
    from opentelemetry.sdk.metrics.export import ConsoleMetricExporter
    CONSOLE_AVAILABLE = True
except ImportError:
    CONSOLE_AVAILABLE = False

logger = logging.getLogger(__name__)


class Metrics:
    """Metrics class"""

    def __init__(self):
        """Initialize Metrics"""
        self.meter = metrics.get_meter(__name__)
        self._exporter = None

    def init_otlp_exporter(self, endpoint: str = None, interval: int = 60000) -> bool:
        """Initialize OTLP exporter for metrics.

        Args:
            endpoint: OTLP endpoint URL. Defaults to OTEL_EXPORTER_OTLP_ENDPOINT env var.
            interval: Export interval in milliseconds. Defaults to 60000ms.

        Returns:
            bool: True if initialization successful, False otherwise.
        """
        if not OTLP_AVAILABLE:
            logger.warning("OTLP exporter is not available. Please install opentelemetry-exporter-otlp.")
            return False

        try:
            if endpoint is None:
                endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

            exporter = OTLPMetricExporter(endpoint=endpoint)
            reader = PeriodicExportingMetricReader(exporter, export_interval_millis=interval)

            from opentelemetry.sdk.metrics import MeterProvider
            provider = MeterProvider(metric_readers=[reader])
            metrics.set_meter_provider(provider)

            self._exporter = exporter
            logger.info(f"OTLP exporter initialized with endpoint: {endpoint}, interval: {interval}ms")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize OTLP exporter: {e}")
            return False

    def init_console_exporter(self) -> bool:
        """Initialize console exporter for metrics debugging.

        Returns:
            bool: True if initialization successful, False otherwise.
        """
        if not CONSOLE_AVAILABLE:
            logger.warning("Console exporter is not available.")
            return False

        try:
            from opentelemetry.sdk.metrics import MeterProvider
            from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

            exporter = ConsoleMetricExporter()
            reader = PeriodicExportingMetricReader(exporter, export_interval_millis=60000)

            provider = MeterProvider(metric_readers=[reader])
            metrics.set_meter_provider(provider)

            self._exporter = exporter
            logger.info("Console exporter initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize console exporter: {e}")
            return False

    def configure(self, config: Dict[str, Any]) -> bool:
        """Configure metrics exporters via dictionary.

        Args:
            config: Configuration dictionary with format:
                {
                    "otlp": {"endpoint": "...", "interval": 60000},
                    "console": {}
                }

        Returns:
            bool: True if any exporter was initialized successfully.
        """
        success = False

        if "otlp" in config:
            otlp_config = config["otlp"]
            endpoint = otlp_config.get("endpoint")
            interval = otlp_config.get("interval", 60000)
            if self.init_otlp_exporter(endpoint=endpoint, interval=interval):
                success = True

        if "console" in config:
            if self.init_console_exporter():
                success = True

        return success

    def create_counter(self, name: str, description: str) -> Counter:
        """Create a counter"""
        return self.meter.create_counter(
            name=name,
            description=description
        )

    def create_histogram(self, name: str, description: str) -> Histogram:
        """Create a histogram"""
        return self.meter.create_histogram(
            name=name,
            description=description
        )

    def create_gauge(self, name: str, description: str) -> Gauge:
        """Create a gauge"""
        return self.meter.create_gauge(
            name=name,
            description=description
        )