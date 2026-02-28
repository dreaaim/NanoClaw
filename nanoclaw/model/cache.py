"""Response cache"""

from typing import Dict, Any, Optional
import time

class ResponseCache:
    """Response cache class"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        """Initialize ResponseCache"""
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.ttl = ttl
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self.cache:
            item = self.cache[key]
            if time.time() - item["timestamp"] < self.ttl:
                return item["value"]
            else:
                # 缓存过期，删除
                del self.cache[key]
        return None
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache"""
        # 如果缓存达到最大大小，删除最旧的项
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache, key=lambda k: self.cache[k]["timestamp"])
            del self.cache[oldest_key]
        
        self.cache[key] = {
            "value": value,
            "timestamp": time.time()
        }
    
    def clear(self) -> None:
        """Clear cache"""
        self.cache.clear()
    
    def get_size(self) -> int:
        """Get cache size"""
        return len(self.cache)