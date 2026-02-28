"""OpenAI client"""

import time
import hashlib
from typing import Dict, Any, Optional, Generator, List
import openai

class OpenAIClient:
    """OpenAI client class"""
    
    def __init__(self, api_key: str, max_retries: int = 3, use_cache: bool = True):
        """Initialize OpenAIClient"""
        self.api_key = api_key
        self.max_retries = max_retries
        self.use_cache = use_cache
        self.cache = OpenAICache() if use_cache else None
        openai.api_key = api_key
    
    def generate(self, model: str, prompt: str = None, messages: List[Dict[str, str]] = None, **kwargs) -> Dict[str, Any]:
        """Generate text using OpenAI API"""
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        # 检查缓存
        if self.use_cache and self.cache:
            cached_response = self.cache.get(model, messages, **kwargs)
            if cached_response:
                return cached_response
        
        retries = 0
        while retries < self.max_retries:
            try:
                response = openai.chat.completions.create(
                    model=model,
                    messages=messages,
                    **kwargs
                )
                result = {
                    "text": response.choices[0].message.content,
                    "usage": {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens
                    }
                }
                
                # 缓存响应
                if self.use_cache and self.cache:
                    self.cache.set(model, messages, result, **kwargs)
                
                return result
            except openai.APIError as e:
                retries += 1
                if retries >= self.max_retries:
                    raise
                time.sleep(2 ** retries)  # 指数退避
    
    def generate_stream(self, model: str, prompt: str = None, messages: List[Dict[str, str]] = None, **kwargs) -> Generator[Dict[str, Any], None, None]:
        """Generate text using OpenAI API with streaming"""
        retries = 0
        while retries < self.max_retries:
            try:
                if messages is None:
                    messages = [{"role": "user", "content": prompt}]
                stream = openai.chat.completions.create(
                    model=model,
                    messages=messages,
                    stream=True,
                    **kwargs
                )
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield {
                            "text": chunk.choices[0].delta.content,
                            "finish_reason": chunk.choices[0].finish_reason
                        }
                return
            except openai.APIError as e:
                retries += 1
                if retries >= self.max_retries:
                    raise
                time.sleep(2 ** retries)  # 指数退避
    
    def get_model_info(self, model: str) -> Dict[str, Any]:
        """Get model information"""
        retries = 0
        while retries < self.max_retries:
            try:
                models = openai.models.list()
                for m in models:
                    if m.id == model:
                        return {
                            "model": m.id,
                            "description": m.description,
                            "max_tokens": 4096  # 默认值，实际应从API获取
                        }
                return {
                    "model": model,
                    "description": f"Model {model} not found",
                    "max_tokens": 4096
                }
            except openai.APIError as e:
                retries += 1
                if retries >= self.max_retries:
                    raise
                time.sleep(2 ** retries)  # 指数退避

class OpenAICache:
    """OpenAI response cache"""
    
    def __init__(self, max_size: int = 1000, expiration_seconds: int = 3600):
        """Initialize OpenAICache"""
        self.max_size = max_size
        self.expiration_seconds = expiration_seconds
        self.cache: Dict[str, Dict[str, Any]] = {}
    
    def _generate_key(self, model: str, messages: List[Dict[str, str]], **kwargs) -> str:
        """Generate cache key"""
        data = f"{model}:{messages}:{kwargs}"
        return hashlib.md5(data.encode()).hexdigest()
    
    def get(self, model: str, messages: List[Dict[str, str]], **kwargs) -> Optional[Dict[str, Any]]:
        """Get cached response"""
        key = self._generate_key(model, messages, **kwargs)
        if key in self.cache:
            item = self.cache[key]
            if time.time() < item["expires_at"]:
                return item["response"]
            else:
                del self.cache[key]
        return None
    
    def set(self, model: str, messages: List[Dict[str, str]], response: Dict[str, Any], **kwargs):
        """Set cached response"""
        if len(self.cache) >= self.max_size:
            # 简单的LRU策略：删除最早的项
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        key = self._generate_key(model, messages, **kwargs)
        self.cache[key] = {
            "response": response,
            "expires_at": time.time() + self.expiration_seconds
        }
    
    def clear(self):
        """Clear all cache"""
        self.cache = {}

class OpenAISession:
    """OpenAI session class for managing conversations"""
    
    def __init__(self, client: OpenAIClient, model: str):
        """Initialize OpenAISession"""
        self.client = client
        self.model = model
        self.messages: List[Dict[str, str]] = []
    
    def add_message(self, role: str, content: str):
        """Add a message to the session"""
        self.messages.append({"role": role, "content": content})
    
    def generate(self, content: str, **kwargs) -> Dict[str, Any]:
        """Generate response with session context"""
        self.add_message("user", content)
        response = self.client.generate(
            model=self.model,
            messages=self.messages,
            **kwargs
        )
        self.add_message("assistant", response["text"])
        return response
    
    def generate_stream(self, content: str, **kwargs) -> Generator[Dict[str, Any], None, None]:
        """Generate streaming response with session context"""
        self.add_message("user", content)
        full_response = ""
        for chunk in self.client.generate_stream(
            model=self.model,
            messages=self.messages,
            **kwargs
        ):
            full_response += chunk["text"]
            yield chunk
        self.add_message("assistant", full_response)
    
    def get_messages(self) -> List[Dict[str, str]]:
        """Get all messages in the session"""
        return self.messages
    
    def clear(self):
        """Clear the session messages"""
        self.messages = []