"""MCP protocol"""

from typing import Dict, Any, Optional

class MCPRequest:
    """MCP request class"""
    
    def __init__(self, model: str, prompt: str, parameters: Optional[Dict[str, Any]] = None):
        """Initialize MCPRequest"""
        self.model = model
        self.prompt = prompt
        self.parameters = parameters or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "model": self.model,
            "prompt": self.prompt,
            "parameters": self.parameters
        }

class MCPResponse:
    """MCP response class"""
    
    def __init__(self, text: str, model: str, usage: Optional[Dict[str, int]] = None, error: Optional[str] = None):
        """Initialize MCPResponse"""
        self.text = text
        self.model = model
        self.usage = usage
        self.error = error
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "text": self.text,
            "model": self.model,
            "usage": self.usage,
            "error": self.error
        }

class MCPError:
    """MCP error class"""
    
    def __init__(self, code: int, message: str):
        """Initialize MCPError"""
        self.code = code
        self.message = message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "code": self.code,
            "message": self.message
        }