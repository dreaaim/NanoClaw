import os
from typing import Any, Dict, List, Optional

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class SandboxConfig:
    DEFAULT_CONFIG = {
        "enabled": True,
        "docker": {
            "host": "unix:///var/run/docker.sock",
            "image": "python:3.10-slim",
            "network_mode": "none"
        },
        "resources": {
            "memory_limit": "512m",
            "cpu_limit": 0.5,
            "timeout": 300,
            "disk_limit": "1g"
        },
        "filesystem": {
            "readonly_paths": ["/usr", "/lib"],
            "writable_paths": ["/tmp/workspace"]
        },
        "network": {
            "allowed_hosts": [],
            "blocked_ports": []
        },
        "security": {
            "enable_privileged_mode": False,
            "cap_drop": ["ALL"]
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        self._config = self._load_default_config()
        if config_path:
            self.load_from_file(config_path)
        self._apply_env_overrides()

    def _load_default_config(self) -> Dict[str, Any]:
        return self._deep_copy(self.DEFAULT_CONFIG)

    def _deep_copy(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: self._deep_copy(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._deep_copy(item) for item in obj]
        else:
            return obj

    def load_from_file(self, config_path: str) -> None:
        if not YAML_AVAILABLE:
            raise ImportError("PyYAML is required to load configuration from YAML files")

        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            file_config = yaml.safe_load(f)

        if file_config and 'sandbox' in file_config:
            self._merge_config(file_config['sandbox'])

    def _merge_config(self, new_config: Dict[str, Any]) -> None:
        for key, value in new_config.items():
            if key in self._config:
                if isinstance(value, dict) and isinstance(self._config[key], dict):
                    self._config[key].update(value)
                else:
                    self._config[key] = value

    def _apply_env_overrides(self) -> None:
        env_mapping = {
            "SANDBOX_ENABLED": ("enabled", lambda v: v.lower() == "true"),
            "SANDBOX_DOCKER_HOST": ("docker.host", str),
            "SANDBOX_DOCKER_IMAGE": ("docker.image", str),
            "SANDBOX_DOCKER_NETWORK": ("docker.network_mode", str),
            "SANDBOX_MEMORY_LIMIT": ("resources.memory_limit", str),
            "SANDBOX_CPU_LIMIT": ("resources.cpu_limit", float),
            "SANDBOX_TIMEOUT": ("resources.timeout", int),
            "SANDBOX_DISK_LIMIT": ("resources.disk_limit", str),
            "SANDBOX_ALLOWED_HOSTS": ("network.allowed_hosts", lambda v: v.split(',') if v else []),
            "SANDBOX_BLOCKED_PORTS": ("network.blocked_ports", lambda v: [int(p) for p in v.split(',')] if v else []),
            "SANDBOX_ENABLE_PRIVILEGED": ("security.enable_privileged_mode", lambda v: v.lower() == "true"),
            "SANDBOX_CAP_DROP": ("security.cap_drop", lambda v: v.split(',') if v else ["ALL"]),
        }

        for env_key, (config_path, transformer) in env_mapping.items():
            env_value = os.getenv(env_key)
            if env_value is not None:
                try:
                    transformed_value = transformer(env_value)
                    self._set_nested(config_path, transformed_value)
                except (ValueError, TypeError):
                    pass

    def _set_nested(self, path: str, value: Any) -> None:
        keys = path.split('.')
        config = self._config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def get_all(self) -> Dict[str, Any]:
        return self._deep_copy(self._config)

    @property
    def enabled(self) -> bool:
        return self._config.get("enabled", True)

    @property
    def docker_host(self) -> str:
        return self._config.get("docker", {}).get("host", "unix:///var/run/docker.sock")

    @property
    def docker_image(self) -> str:
        return self._config.get("docker", {}).get("image", "python:3.10-slim")

    @property
    def docker_network_mode(self) -> str:
        return self._config.get("docker", {}).get("network_mode", "none")

    @property
    def memory_limit(self) -> str:
        return self._config.get("resources", {}).get("memory_limit", "512m")

    @property
    def cpu_limit(self) -> float:
        return self._config.get("resources", {}).get("cpu_limit", 0.5)

    @property
    def timeout(self) -> int:
        return self._config.get("resources", {}).get("timeout", 300)

    @property
    def disk_limit(self) -> str:
        return self._config.get("resources", {}).get("disk_limit", "1g")

    @property
    def readonly_paths(self) -> List[str]:
        return self._config.get("filesystem", {}).get("readonly_paths", ["/usr", "/lib"])

    @property
    def writable_paths(self) -> List[str]:
        return self._config.get("filesystem", {}).get("writable_paths", ["/tmp/workspace"])

    @property
    def allowed_hosts(self) -> List[str]:
        return self._config.get("network", {}).get("allowed_hosts", [])

    @property
    def blocked_ports(self) -> List[int]:
        return self._config.get("network", {}).get("blocked_ports", [])

    @property
    def enable_privileged_mode(self) -> bool:
        return self._config.get("security", {}).get("enable_privileged_mode", False)

    @property
    def cap_drop(self) -> List[str]:
        return self._config.get("security", {}).get("cap_drop", ["ALL"])

    @staticmethod
    def get_example_yaml() -> str:
        return """# NanoClaw Sandbox Configuration Example
# Save this file as sandbox_config.yaml and load it with SandboxConfig('sandbox_config.yaml')

sandbox:
  enabled: true
  docker:
    host: "unix:///var/run/docker.sock"
    image: "python:3.10-slim"
    network_mode: "none"  # Options: none, bridge, host
  resources:
    memory_limit: "512m"  # e.g., "512m", "1g", "2g"
    cpu_limit: 0.5        # CPU limit as fraction (0.5 = 50%)
    timeout: 300          # Timeout in seconds
    disk_limit: "1g"      # Disk space limit
  filesystem:
    readonly_paths:
      - "/usr"
      - "/lib"
      - "/bin"
      - "/opt"
    writable_paths:
      - "/tmp/workspace"
      - "/tmp/sandbox"
  network:
    allowed_hosts: []     # Whitelist of allowed domains/IPs (empty = block all)
    blocked_ports: []     # List of blocked ports (e.g., [22, 3389])
  security:
    enable_privileged_mode: false  # NEVER set to true in production
    cap_drop: ["ALL"]              # Drop all capabilities by default
"""
