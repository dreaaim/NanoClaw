"""OpenAI client tests"""

import pytest
from unittest.mock import Mock, patch
import sys
import os

# 直接导入openai模块，避免通过nanoclaw.__init__导入导致的依赖问题
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from nanoclaw.model.openai import OpenAIClient, OpenAISession, OpenAICache

class TestOpenAIClient:
    """Test OpenAIClient class"""
    
    def setup_method(self):
        """Setup test method"""
        self.api_key = "test-api-key"
        self.client = OpenAIClient(self.api_key)
    
    @patch('nanoclaw.model.openai.openai.chat.completions.create')
    def test_generate(self, mock_create):
        """Test generate method"""
        # Mock response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30
        mock_create.return_value = mock_response
        
        # Test generate
        result = self.client.generate(
            model="gpt-3.5-turbo",
            prompt="Test prompt"
        )
        
        assert result["text"] == "Test response"
        assert result["usage"]["prompt_tokens"] == 10
        assert result["usage"]["completion_tokens"] == 20
        assert result["usage"]["total_tokens"] == 30
        mock_create.assert_called_once()
    
    @patch('nanoclaw.model.openai.openai.chat.completions.create')
    def test_generate_with_messages(self, mock_create):
        """Test generate method with messages"""
        # Mock response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30
        mock_create.return_value = mock_response
        
        # Test generate with messages
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": "Test prompt"}
        ]
        result = self.client.generate(
            model="gpt-3.5-turbo",
            messages=messages
        )
        
        assert result["text"] == "Test response"
        mock_create.assert_called_once()
    
    @patch('nanoclaw.model.openai.openai.chat.completions.create')
    def test_generate_stream(self, mock_create):
        """Test generate_stream method"""
        # Mock stream response
        mock_chunk1 = Mock()
        mock_chunk1.choices = [Mock()]
        mock_chunk1.choices[0].delta.content = "Hello"
        mock_chunk1.choices[0].finish_reason = None
        
        mock_chunk2 = Mock()
        mock_chunk2.choices = [Mock()]
        mock_chunk2.choices[0].delta.content = " world"
        mock_chunk2.choices[0].finish_reason = "stop"
        
        mock_create.return_value = [mock_chunk1, mock_chunk2]
        
        # Test generate_stream
        stream = self.client.generate_stream(
            model="gpt-3.5-turbo",
            prompt="Test prompt"
        )
        
        chunks = list(stream)
        assert len(chunks) == 2
        assert chunks[0]["text"] == "Hello"
        assert chunks[0]["finish_reason"] is None
        assert chunks[1]["text"] == " world"
        assert chunks[1]["finish_reason"] == "stop"
        mock_create.assert_called_once()
    
    @patch('nanoclaw.model.openai.openai.models.list')
    def test_get_model_info(self, mock_list):
        """Test get_model_info method"""
        # Mock model list
        mock_model = Mock()
        mock_model.id = "gpt-3.5-turbo"
        mock_model.description = "Test model"
        mock_list.return_value = [mock_model]
        
        # Test get_model_info
        result = self.client.get_model_info("gpt-3.5-turbo")
        
        assert result["model"] == "gpt-3.5-turbo"
        assert result["description"] == "Test model"
        assert result["max_tokens"] == 4096
        mock_list.assert_called_once()

class TestOpenAISession:
    """Test OpenAISession class"""
    
    def setup_method(self):
        """Setup test method"""
        self.api_key = "test-api-key"
        self.client = OpenAIClient(self.api_key)
        self.session = OpenAISession(self.client, "gpt-3.5-turbo")
    
    def test_add_message(self):
        """Test add_message method"""
        self.session.add_message("user", "Test message")
        messages = self.session.get_messages()
        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Test message"
    
    def test_clear(self):
        """Test clear method"""
        self.session.add_message("user", "Test message")
        self.session.clear()
        messages = self.session.get_messages()
        assert len(messages) == 0

class TestOpenAICache:
    """Test OpenAICache class"""
    
    def setup_method(self):
        """Setup test method"""
        self.cache = OpenAICache(max_size=10, expiration_seconds=1)
    
    def test_set_and_get(self):
        """Test set and get methods"""
        model = "gpt-3.5-turbo"
        messages = [{"role": "user", "content": "Test prompt"}]
        response = {"text": "Test response", "usage": {"total_tokens": 10}}
        
        # Set cache
        self.cache.set(model, messages, response)
        
        # Get cache
        cached_response = self.cache.get(model, messages)
        assert cached_response == response
    
    def test_cache_expiration(self):
        """Test cache expiration"""
        model = "gpt-3.5-turbo"
        messages = [{"role": "user", "content": "Test prompt"}]
        response = {"text": "Test response", "usage": {"total_tokens": 10}}
        
        # Set cache
        self.cache.set(model, messages, response)
        
        # Wait for expiration
        import time
        time.sleep(1.1)
        
        # Get cache (should be None)
        cached_response = self.cache.get(model, messages)
        assert cached_response is None
    
    def test_cache_size_limit(self):
        """Test cache size limit"""
        model = "gpt-3.5-turbo"
        
        # Add more items than max_size
        for i in range(11):
            messages = [{"role": "user", "content": f"Test prompt {i}"}]
            response = {"text": f"Test response {i}", "usage": {"total_tokens": 10}}
            self.cache.set(model, messages, response)
        
        # Check that only 10 items are in cache
        assert len(self.cache.cache) == 10