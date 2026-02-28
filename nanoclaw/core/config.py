"""Configuration management"""

import os
from typing import Dict, Any

class Config:
    """Configuration class"""
    
    def __init__(self):
        """Initialize Config"""
        self.config = {
            "api": {
                "host": os.getenv("API_HOST", "0.0.0.0"),
                "port": int(os.getenv("API_PORT", "8000"))
            },
            "model": {
                "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
                "default_model": os.getenv("DEFAULT_MODEL", "gpt-3.5-turbo")
            },
            "observability": {
                "enabled": os.getenv("OBSERVABILITY_ENABLED", "true").lower() == "true"
            },
            "sandbox": {
                "enabled": os.getenv("SANDBOX_ENABLED", "true").lower() == "true"
            },
            "memory": {
                "provider": os.getenv("MEMORY_PROVIDER", "chroma"),
                "collection_name": os.getenv("MEMORY_COLLECTION", "nanoclaw_memory"),
                "embedding_model": os.getenv("MEMORY_EMBEDDING_MODEL", "gpt-4o-mini"),
                "short_term_limit": int(os.getenv("MEMORY_SHORT_TERM_LIMIT", "100")),
                "api_key": os.getenv("OPENAI_API_KEY", "")
            },
            "thread_pool": {
                "max_workers": int(os.getenv("THREAD_POOL_MAX_WORKERS", "10")),
                "queue_size": int(os.getenv("THREAD_POOL_QUEUE_SIZE", "1000")),
                "keep_alive_time": int(os.getenv("THREAD_POOL_KEEP_ALIVE_TIME", "60")),
                "name_prefix": os.getenv("THREAD_POOL_NAME_PREFIX", "nanoclaw-")
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        keys = key.split(".")
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value"""
        keys = key.split(".")
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration"""
        return self.config