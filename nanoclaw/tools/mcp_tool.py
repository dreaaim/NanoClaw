"""MCP tool integration"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import httpx
import json
from .base import BaseTool


class ConnectionType(Enum):
    """MCP connection type"""
    HOSTED = "hosted"
    LOCAL = "local"


@dataclass
class MCPConnectionConfig:
    """MCP connection configuration"""
    connection_type: ConnectionType
    endpoint: str
    auth_token: Optional[str] = None

    def __post_init__(self):
        if isinstance(self.connection_type, str):
            self.connection_type = ConnectionType(self.connection_type)


@dataclass
class MCPToolDefinition:
    """MCP tool definition"""
    name: str
    description: str
    input_schema: Dict[str, Any]


class MCPClient:
    """MCP client for connecting to MCP servers"""

    def __init__(self, config: MCPConnectionConfig):
        self.config = config
        self._session: Optional[httpx.Client] = None
        self._tools: List[MCPToolDefinition] = []
        self._connected = False

    def connect(self) -> bool:
        """Connect to MCP server"""
        if self._connected:
            return True
        try:
            headers = {}
            if self.config.auth_token:
                headers["Authorization"] = f"Bearer {self.config.auth_token}"
            self._session = httpx.Client(
                base_url=self.config.endpoint,
                headers=headers,
                timeout=30.0
            )
            response = self._session.get("/health")
            response.raise_for_status()
            self._connected = True
            self.discover_tools()
            return True
        except Exception:
            self._connected = False
            return False

    def disconnect(self) -> None:
        """Disconnect from MCP server"""
        if self._session:
            self._session.close()
            self._session = None
        self._connected = False
        self._tools = []

    def discover_tools(self) -> List[MCPToolDefinition]:
        """Discover available tools from MCP server"""
        if not self._connected:
            raise RuntimeError("Not connected to MCP server")
        try:
            response = self._session.get("/tools")
            response.raise_for_status()
            data = response.json()
            self._tools = [
                MCPToolDefinition(
                    name=tool.get("name", ""),
                    description=tool.get("description", ""),
                    input_schema=tool.get("inputSchema", {})
                )
                for tool in data.get("tools", [])
            ]
            return self._tools
        except Exception:
            self._tools = []
            return self._tools

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on the MCP server"""
        if not self._connected:
            raise RuntimeError("Not connected to MCP server")
        try:
            payload = {
                "name": tool_name,
                "arguments": arguments
            }
            response = self._session.post("/tools/call", json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}

    def get_tools(self) -> List[MCPToolDefinition]:
        """Get discovered tools"""
        return self._tools

    @property
    def is_connected(self) -> bool:
        return self._connected


class LocalMCPClient(MCPClient):
    """Local MCP client for custom MCP servers"""

    def __init__(
        self,
        endpoint: str,
        auth_token: Optional[str] = None,
        command: Optional[str] = None,
        args: Optional[List[str]] = None
    ):
        config = MCPConnectionConfig(
            connection_type=ConnectionType.LOCAL,
            endpoint=endpoint,
            auth_token=auth_token
        )
        super().__init__(config)
        self.command = command
        self._process: Any = None
        self._args = args or []

    def start_server(self) -> bool:
        """Start local MCP server process"""
        import subprocess
        try:
            self._process = subprocess.Popen(
                [self.command] + self._args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            return self.connect()
        except Exception:
            return False

    def stop_server(self) -> None:
        """Stop local MCP server process"""
        if self._process:
            self._process.terminate()
            self._process.wait()
            self._process = None
        self.disconnect()


class HostedMCPClient(MCPClient):
    """Hosted MCP client for Microsoft Foundry"""

    def __init__(
        self,
        endpoint: str,
        auth_token: Optional[str] = None,
        project_id: Optional[str] = None
    ):
        config = MCPConnectionConfig(
            connection_type=ConnectionType.HOSTED,
            endpoint=endpoint,
            auth_token=auth_token
        )
        super().__init__(config)
        self.project_id = project_id
        self._base_headers = {
            "Content-Type": "application/json"
        }
        if auth_token:
            self._base_headers["Authorization"] = f"Bearer {auth_token}"
        if project_id:
            self._base_headers["X-Project-Id"] = project_id

    def connect(self) -> bool:
        """Connect to hosted MCP server"""
        try:
            self._session = httpx.Client(
                base_url=self.config.endpoint,
                headers=self._base_headers,
                timeout=60.0
            )
            response = self._session.get("/api/mcp/health")
            response.raise_for_status()
            self._connected = True
            self.discover_tools()
            return True
        except Exception:
            self._connected = False
            return False

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on hosted MCP server"""
        if not self._connected:
            raise RuntimeError("Not connected to MCP server")
        try:
            payload = {
                "tool": tool_name,
                "input": arguments
            }
            response = self._session.post("/api/mcp/tools/invoke", json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}


class MCPTool(BaseTool):
    """MCP tool wrapper for unified tool interface"""

    def __init__(
        self,
        tool_definition: MCPToolDefinition,
        client: MCPClient,
        **kwargs
    ):
        super().__init__(
            name=tool_definition.name,
            description=tool_definition.description,
            category="mcp"
        )
        self._tool_definition = tool_definition
        self._client = client
        self._input_schema = tool_definition.input_schema

    def execute(self, **kwargs) -> Any:
        """Execute the MCP tool"""
        return self._client.call_tool(self.name, kwargs)

    def get_schema(self) -> Dict[str, Any]:
        """Return OpenAI-style tool definition schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self._input_schema or {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }


class MCPClientFactory:
    """Factory for creating MCP clients"""

    @staticmethod
    def create_client(
        connection_type: str,
        endpoint: str,
        auth_token: Optional[str] = None,
        **kwargs
    ) -> MCPClient:
        """Create MCP client based on connection type"""
        if connection_type == "hosted":
            return HostedMCPClient(
                endpoint=endpoint,
                auth_token=auth_token,
                project_id=kwargs.get("project_id")
            )
        elif connection_type == "local":
            return LocalMCPClient(
                endpoint=endpoint,
                auth_token=auth_token,
                command=kwargs.get("command"),
                args=kwargs.get("args")
            )
        else:
            raise ValueError(f"Unsupported connection type: {connection_type}")
