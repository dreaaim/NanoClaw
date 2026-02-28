"""MCP handler"""

from typing import Dict, Any
from .protocol import MCPRequest, MCPResponse, MCPError

class MCPHandler:
    """MCP handler class"""
    
    def __init__(self, model_client):
        """Initialize MCPHandler"""
        self.model_client = model_client
    
    def handle_request(self, request: MCPRequest) -> MCPResponse:
        """Handle MCP request"""
        try:
            # 调用模型客户端处理请求
            response = self.model_client.generate(
                model=request.model,
                prompt=request.prompt,
                **request.parameters
            )
            
            # 构建MCP响应
            return MCPResponse(
                text=response.get("text", ""),
                model=request.model,
                usage=response.get("usage", None)
            )
        except Exception as e:
            # 处理错误
            return MCPResponse(
                text="",
                model=request.model,
                error=str(e)
            )
    
    def handle_error(self, error: Exception) -> MCPError:
        """Handle error"""
        return MCPError(
            code=500,
            message=str(error)
        )