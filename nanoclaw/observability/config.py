"""Observability configuration management"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ObservabilityConfig:
    """Configuration class for observability settings.

    Supports loading configuration from environment variables or config files (JSON/YAML).
    """

    DEFAULT_CONFIG_KEYS = [
        "OTEL_EXPORTER_OTLP_ENDPOINT",
        "OTEL_EXPORTER_OTLP_PROTOCOL",
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
        "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT",
        "OTEL_EXPORTER_OTLP_METRICS_INTERVAL",
        "JAEGER_AGENT_HOST",
        "JAEGER_AGENT_PORT",
        "OTEL_SERVICE_NAME",
        "NANOCLAW_ENABLE_CONSOLE_EXPORTER",
        "NANOCLAW_ENABLE_OTLP",
        "NANOCLAW_ENABLE_JAEGER",
        "NANOCLAW_LOG_LEVEL",
    ]

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize ObservabilityConfig.

        Args:
            config: Optional configuration dictionary. If not provided, config will be
                   loaded from environment variables.
        """
        self._config: Dict[str, Any] = config if config else {}
        if not config:
            self._load_from_env()

    def _load_from_env(self) -> None:
        """Load configuration from environment variables."""
        for key in self.DEFAULT_CONFIG_KEYS:
            value = os.environ.get(key)
            if value is not None:
                if key in ("OTEL_EXPORTER_OTLP_METRICS_INTERVAL", "JAEGER_AGENT_PORT"):
                    try:
                        self._config[key] = int(value)
                    except ValueError:
                        logger.warning(f"Invalid integer value for {key}: {value}")
                elif key in ("NANOCLAW_ENABLE_CONSOLE_EXPORTER", "NANOCLAW_ENABLE_OTLP", "NANOCLAW_ENABLE_JAEGER"):
                    self._config[key] = value.lower() in ("true", "1", "yes", "on")
                else:
                    self._config[key] = value

    @classmethod
    def from_file(cls, file_path: str) -> "ObservabilityConfig":
        """Load configuration from a JSON or YAML file.

        Args:
            file_path: Path to the configuration file.

        Returns:
            ObservabilityConfig instance with loaded configuration.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")

        config: Dict[str, Any] = {}

        try:
            with open(path, "r", encoding="utf-8") as f:
                if path.suffix in (".yaml", ".yml"):
                    try:
                        import yaml
                        config = yaml.safe_load(f) or {}
                    except ImportError:
                        logger.warning("PyYAML not installed, trying to parse YAML as JSON")
                        config = json.load(f)
                elif path.suffix == ".json":
                    config = json.load(f)
                else:
                    raise ValueError(f"Unsupported config file format: {path.suffix}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON config: {e}")
        except Exception as e:
            raise ValueError(f"Failed to load config file: {e}")

        return cls(config)

    @classmethod
    def from_env(cls) -> "ObservabilityConfig":
        """Load configuration from environment variables.

        Returns:
            ObservabilityConfig instance with configuration from environment.
        """
        return cls()

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key.

        Args:
            key: Configuration key.
            default: Default value if key not found.

        Returns:
            Configuration value or default.
        """
        return self._config.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary.

        Returns:
            Configuration dictionary.
        """
        return self._config.copy()

    @property
    def otel_exporter_otlp_endpoint(self) -> Optional[str]:
        """Get OTLP endpoint."""
        return self.get("OTEL_EXPORTER_OTLP_ENDPOINT")

    @property
    def otel_exporter_otlp_protocol(self) -> Optional[str]:
        """Get OTLP protocol."""
        return self.get("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc")

    @property
    def otel_exporter_otlp_traces_endpoint(self) -> Optional[str]:
        """Get OTLP traces endpoint."""
        return self.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")

    @property
    def otel_exporter_otlp_metrics_endpoint(self) -> Optional[str]:
        """Get OTLP metrics endpoint."""
        return self.get("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT")

    @property
    def otel_exporter_otlp_metrics_interval(self) -> int:
        """Get metrics export interval in milliseconds."""
        return self.get("OTEL_EXPORTER_OTLP_METRICS_INTERVAL", 60000)

    @property
    def jaeger_agent_host(self) -> str:
        """Get Jaeger agent host."""
        return self.get("JAEGER_AGENT_HOST", "localhost")

    @property
    def jaeger_agent_port(self) -> int:
        """Get Jaeger agent port."""
        return self.get("JAEGER_AGENT_PORT", 6831)

    @property
    def otel_service_name(self) -> Optional[str]:
        """Get service name."""
        return self.get("OTEL_SERVICE_NAME")

    @property
    def nanoclaw_enable_console_exporter(self) -> bool:
        """Check if console exporter is enabled."""
        return self.get("NANOCLAW_ENABLE_CONSOLE_EXPORTER", False)

    @property
    def nanoclaw_enable_otlp(self) -> bool:
        """Check if OTLP exporter is enabled."""
        return self.get("NANOCLAW_ENABLE_OTLP", False)

    @property
    def nanoclaw_enable_jaeger(self) -> bool:
        """Check if Jaeger exporter is enabled."""
        return self.get("NANOCLAW_ENABLE_JAEGER", False)

    @property
    def nanoclaw_log_level(self) -> str:
        """Get log level."""
        return self.get("NANOCLAW_LOG_LEVEL", "INFO")


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Load observability configuration.

    If config_path is provided, loads from file (JSON/YAML).
    Otherwise, loads from environment variables.

    Args:
        config_path: Optional path to configuration file.

    Returns:
        Configuration dictionary.

    Raises:
        FileNotFoundError: If config file not found.
        ValueError: If config file format is invalid.
    """
    if config_path:
        config = ObservabilityConfig.from_file(config_path)
        return config.to_dict()
    else:
        config = ObservabilityConfig.from_env()
        return config.to_dict()


def init_from_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Initialize Tracing and Metrics modules from configuration dictionary.

    Args:
        config: Configuration dictionary with observability settings.

    Returns:
        Dictionary with initialization results for each component.
        Format: {"tracing": bool, "metrics": bool, "details": dict}
    """
    results: Dict[str, Any] = {
        "tracing": False,
        "metrics": False,
        "details": {}
    }

    log_level = config.get("NANOCLAW_LOG_LEVEL", "INFO")
    try:
        logging.getLogger("nanoclaw").setLevel(log_level)
        logging.getLogger("opentelemetry").setLevel(log_level)
    except Exception as e:
        logger.warning(f"Failed to set log level: {e}")

    enable_console = config.get("NANOCLAW_ENABLE_CONSOLE_EXPORTER", False)
    enable_otlp = config.get("NANOCLAW_ENABLE_OTLP", False)
    enable_jaeger = config.get("NANOCLAW_ENABLE_JAEGER", False)

    tracing_config: Dict[str, Any] = {}
    metrics_config: Dict[str, Any] = {}

    if enable_console:
        tracing_config["console"] = {}
        metrics_config["console"] = {}

    if enable_otlp:
        otlp_endpoint = config.get("OTEL_EXPORTER_OTLP_ENDPOINT")
        traces_endpoint = config.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
        metrics_endpoint = config.get("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT")
        metrics_interval = config.get("OTEL_EXPORTER_OTLP_METRICS_INTERVAL", 60000)
        protocol = config.get("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc")

        tracing_config["otlp"] = {
            "endpoint": traces_endpoint or otlp_endpoint,
            "insecure": protocol == "grpc"
        }

        metrics_config["otlp"] = {
            "endpoint": metrics_endpoint or otlp_endpoint,
            "interval": metrics_interval
        }

    if enable_jaeger:
        agent_host = config.get("JAEGER_AGENT_HOST", "localhost")
        agent_port = config.get("JAEGER_AGENT_PORT", 6831)
        tracing_config["jaeger"] = {
            "agent_host": agent_host,
            "agent_port": agent_port
        }

    if tracing_config:
        try:
            from .tracing import Tracing
            tracing = Tracing()
            success = tracing.configure(tracing_config)
            results["tracing"] = success
            results["details"]["tracing"] = "initialized successfully" if success else "initialization failed"
        except Exception as e:
            logger.error(f"Failed to initialize tracing: {e}")
            results["details"]["tracing"] = str(e)

    if metrics_config:
        try:
            from .metrics import Metrics
            metrics = Metrics()
            success = metrics.configure(metrics_config)
            results["metrics"] = success
            results["details"]["metrics"] = "initialized successfully" if success else "initialization failed"
        except Exception as e:
            logger.error(f"Failed to initialize metrics: {e}")
            results["details"]["metrics"] = str(e)

    return results
