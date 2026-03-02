"""
MCP Client for IBM Cloud VSI Agent.

Uses the official MCP Python SDK to communicate with the VSI MCP Server
via stdio transport (subprocess) or SSE transport (HTTP).
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.types import CallToolResult, TextContent, ListToolsResult

logger = logging.getLogger(__name__)


class MCPClientError(Exception):
    """Raised when an MCP tool call fails."""


class VSIMCPClient:
    """
    Async MCP Client for the IBM Cloud VSI MCP Server.

    Supports two transport modes:
    - stdio: launches the MCP server as a subprocess (local development)
    - sse:   connects to a running MCP server via HTTP SSE (production/container)
    """

    def __init__(
        self,
        transport: str = "sse",
        server_url: str = "http://localhost:8000",
        server_command: Optional[str] = None,
        server_args: Optional[list[str]] = None,
        timeout: int = 30,
    ):
        """
        :param transport: 'sse' or 'stdio'
        :param server_url: URL for SSE transport (e.g. http://localhost:8000/sse)
        :param server_command: command to launch MCP server for stdio transport
        :param server_args: arguments for the stdio server command
        :param timeout: tool call timeout in seconds
        """
        if transport not in ("sse", "stdio"):
            raise ValueError(f"Unsupported transport: '{transport}'. Use 'sse' or 'stdio'.")

        self.transport = transport
        self.server_url = server_url.rstrip("/")
        self.server_command = server_command or "python"
        self.server_args = server_args or ["-m", "vsi_mcp_server"]
        self.timeout = timeout

    @asynccontextmanager
    async def _session(self) -> AsyncGenerator[ClientSession, None]:
        """
        Context manager that yields an active MCP ClientSession.
        Handles both stdio and SSE transports.
        """
        if self.transport == "stdio":
            server_params = StdioServerParameters(
                command=self.server_command,
                args=self.server_args,
                env=None,
            )
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session
        else:
            sse_url = f"{self.server_url}/sse"
            async with sse_client(sse_url) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session

    async def list_tools(self) -> list[Dict[str, Any]]:
        """
        List all tools available on the MCP server.

        :return: list of tool descriptors (name, description, inputSchema)
        """
        async with self._session() as session:
            result: ListToolsResult = await session.list_tools()
            tools: list[dict[str, Any]] = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.inputSchema,
                }
                for tool in result.tools
            ]
            logger.info("Available MCP tools: %s", [t["name"] for t in tools])
            return tools

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Call a tool on the MCP server and return the parsed result.

        :param tool_name: name of the tool to call
        :param arguments: tool input arguments
        :return: parsed result (string or dict)
        :raises MCPClientError: if the tool call returns an error
        """
        if arguments is None:
            arguments = {}

        logger.debug("Calling MCP tool '%s' with args: %s", tool_name, arguments)

        async with self._session() as session:
            result: CallToolResult = await asyncio.wait_for(
                session.call_tool(tool_name, arguments=arguments),
                timeout=self.timeout,
            )

        if result.isError:
            error_text: str = _extract_text(result)
            logger.error("MCP tool '%s' returned error: %s", tool_name, error_text)
            raise MCPClientError(f"Tool '{tool_name}' failed: {error_text}")

        parsed = _extract_text(result)
        logger.info("MCP tool '%s' succeeded: %s", tool_name, parsed)
        return parsed


def _extract_text(result: CallToolResult) -> str:
    """Extract text content from a CallToolResult."""
    texts = []
    for content in result.content:
        if isinstance(content, TextContent):
            texts.append(content.text)
        else:
            texts.append(str(content))
    return "\n".join(texts)


# ---------------------------------------------------------------------------
# Convenience sync wrapper for non-async callers
# ---------------------------------------------------------------------------


class SyncVSIMCPClient:
    """
    Synchronous wrapper around VSIMCPClient.
    Useful for scripts and CLI tools that are not async.
    """

    def __init__(self, **kwargs: Any) -> None:
        self._async_client = VSIMCPClient(**kwargs)

    def _run(self, coro: Any) -> Any:
        return asyncio.run(main=coro)

    def list_tools(self) -> list[Dict[str, Any]]:
        return self._run(self._async_client.list_tools())

    def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
        return self._run(coro=self._async_client.call_tool(tool_name, arguments))
