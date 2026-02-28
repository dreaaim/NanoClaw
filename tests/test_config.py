"""Test Config functionality"""

import os
import pytest
from nanoclaw.core.config import Config

class TestConfig:
    """Test Config class"""
    
    def setup_method(self):
        """Set up test environment"""
        # 保存原始环境变量
        self.original_env = os.environ.copy()
        # 清除可能影响测试的环境变量
        for key in list(os.environ.keys()):
            if key.startswith(('API_', 'MODEL_', 'OBSERVABILITY_', 'SANDBOX_', 'MEMORY_', 'THREAD_POOL_')):
                del os.environ[key]
        self.config = Config()
    
    def teardown_method(self):
        """Clean up test environment"""
        # 恢复原始环境变量
        os.environ.clear()
        os.environ.update(self.original_env)
    
    def test_initialization(self):
        """Test Config initialization with default values"""
        config = Config()
        assert config.get("api.host") == "0.0.0.0"
        assert config.get("api.port") == 8000
        assert config.get("model.openai_api_key") == ""
        assert config.get("model.default_model") == "gpt-3.5-turbo"
        assert config.get("observability.enabled") is True
        assert config.get("sandbox.enabled") is True
        assert config.get("memory.provider") == "chroma"
        assert config.get("memory.collection_name") == "nanoclaw_memory"
        assert config.get("memory.embedding_model") == "gpt-4o-mini"
        assert config.get("memory.short_term_limit") == 100
        assert config.get("memory.api_key") == ""
        assert config.get("thread_pool.max_workers") == 10
        assert config.get("thread_pool.queue_size") == 1000
        assert config.get("thread_pool.keep_alive_time") == 60
        assert config.get("thread_pool.name_prefix") == "nanoclaw-"
    
    def test_get_with_environment_variables(self):
        """Test Config initialization with environment variables"""
        # 设置环境变量
        os.environ["API_HOST"] = "127.0.0.1"
        os.environ["API_PORT"] = "9000"
        os.environ["OPENAI_API_KEY"] = "test_key"
        os.environ["DEFAULT_MODEL"] = "gpt-4"
        os.environ["OBSERVABILITY_ENABLED"] = "false"
        os.environ["SANDBOX_ENABLED"] = "false"
        os.environ["MEMORY_PROVIDER"] = "mem0"
        os.environ["MEMORY_COLLECTION"] = "test_collection"
        os.environ["MEMORY_EMBEDDING_MODEL"] = "text-embedding-3-small"
        os.environ["MEMORY_SHORT_TERM_LIMIT"] = "50"
        os.environ["THREAD_POOL_MAX_WORKERS"] = "5"
        os.environ["THREAD_POOL_QUEUE_SIZE"] = "500"
        os.environ["THREAD_POOL_KEEP_ALIVE_TIME"] = "30"
        os.environ["THREAD_POOL_NAME_PREFIX"] = "test-"
        
        # 重新初始化配置
        config = Config()
        
        # 验证环境变量被正确读取
        assert config.get("api.host") == "127.0.0.1"
        assert config.get("api.port") == 9000
        assert config.get("model.openai_api_key") == "test_key"
        assert config.get("model.default_model") == "gpt-4"
        assert config.get("observability.enabled") is False
        assert config.get("sandbox.enabled") is False
        assert config.get("memory.provider") == "mem0"
        assert config.get("memory.collection_name") == "test_collection"
        assert config.get("memory.embedding_model") == "text-embedding-3-small"
        assert config.get("memory.short_term_limit") == 50
        assert config.get("memory.api_key") == "test_key"  # 应该从 OPENAI_API_KEY 继承
        assert config.get("thread_pool.max_workers") == 5
        assert config.get("thread_pool.queue_size") == 500
        assert config.get("thread_pool.keep_alive_time") == 30
        assert config.get("thread_pool.name_prefix") == "test-"
    
    def test_get_nonexistent_key(self):
        """Test getting a nonexistent key"""
        assert self.config.get("nonexistent.key") is None
        assert self.config.get("nonexistent.key", "default_value") == "default_value"
    
    def test_set(self):
        """Test setting a configuration value"""
        self.config.set("api.host", "localhost")
        assert self.config.get("api.host") == "localhost"
        
        # 测试设置嵌套键
        self.config.set("new.section.value", "test")
        assert self.config.get("new.section.value") == "test"
    
    def test_get_all(self):
        """Test getting all configuration"""
        config_dict = self.config.get_all()
        assert isinstance(config_dict, dict)
        assert "api" in config_dict
        assert "model" in config_dict
        assert "observability" in config_dict
        assert "sandbox" in config_dict
        assert "memory" in config_dict
        assert "thread_pool" in config_dict
