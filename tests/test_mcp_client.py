"""
Tests for src/mcp_client.py

Uses unittest.mock to avoid real network calls.
"""

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from tools.mcp_client import MCPClientError, VSIMCPClient, _extract_text
from mcp.types import CallToolResult, TextContent


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_tool_result(text: str, is_error: bool = False) -> CallToolResult:
    """Build a fake CallToolResult."""
    content: TextContent = TextContent(type="text", text=text)
    return CallToolResult(content=[content], isError=is_error)


# ---------------------------------------------------------------------------
# _extract_text
# ---------------------------------------------------------------------------


class TestExtractText:
    def test_single_text_content(self) -> None:
        result: CallToolResult = _make_tool_result(text="hello")
        assert _extract_text(result) == "hello"

    def test_error_result_text(self) -> None:
        result: CallToolResult = _make_tool_result(text="something went wrong", is_error=True)
        assert _extract_text(result) == "something went wrong"


# ---------------------------------------------------------------------------
# VSIMCPClient
# ---------------------------------------------------------------------------


class TestVSIMCPClientInit:
    def test_default_transport_is_sse(self) -> None:
        client: VSIMCPClient = VSIMCPClient()
        assert client.transport == "sse"

    def test_invalid_transport_raises(self):
        with pytest.raises(ValueError, match="Unsupported transport"):
            VSIMCPClient(transport="grpc")

    def test_server_url_trailing_slash_stripped(self) -> None:
        client: VSIMCPClient = VSIMCPClient(server_url="http://localhost:8000/")
        assert client.server_url == "http://localhost:8000"


class TestVSIMCPClientCallTool:
    @pytest.mark.asyncio
    async def test_successful_call_returns_text(self) -> None:
        client: VSIMCPClient = VSIMCPClient(transport="sse", server_url="http://fake:8000")
        fake_result: CallToolResult = _make_tool_result('{"id": "vsi-001"}')

        mock_session: AsyncMock = AsyncMock()
        mock_session.call_tool = AsyncMock(return_value=fake_result)

        with patch.object(client, "_session") as mock_ctx:
            mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.call_tool(tool_name="list_vsis", arguments={"vpc_id": "vpc-123"})

        assert '{"id": "vsi-001"}' in result
        mock_session.call_tool.assert_called_once_with("list_vsis", arguments={"vpc_id": "vpc-123"})

    @pytest.mark.asyncio
    async def test_error_result_raises_mcp_client_error(self) -> None:
        client: VSIMCPClient = VSIMCPClient(transport="sse", server_url="http://fake:8000")
        fake_result: CallToolResult = _make_tool_result("VSI not found", is_error=True)

        mock_session: AsyncMock = AsyncMock()
        mock_session.call_tool = AsyncMock(return_value=fake_result)

        with patch.object(client, "_session") as mock_ctx:
            mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(MCPClientError, match="VSI not found"):
                await client.call_tool(tool_name="delete_vsi", arguments={"vsi_id": "bad-id"})

    @pytest.mark.asyncio
    async def test_default_empty_arguments(self) -> None:
        client: VSIMCPClient = VSIMCPClient(transport="sse", server_url="http://fake:8000")
        fake_result: CallToolResult = _make_tool_result("[]")

        mock_session: AsyncMock = AsyncMock()
        mock_session.call_tool = AsyncMock(return_value=fake_result)

        with patch.object(client, "_session") as mock_ctx:
            mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.call_tool(tool_name="list_vsis")

        mock_session.call_tool.assert_called_once_with("list_vsis", arguments={})


class TestVSIMCPClientListTools:
    @pytest.mark.asyncio
    async def test_list_tools_returns_descriptors(self) -> None:
        client: VSIMCPClient = VSIMCPClient(transport="sse", server_url="http://fake:8000")

        fake_tool: MagicMock = MagicMock()
        fake_tool.name = "create_vsi"
        fake_tool.description = "Create a VSI"
        fake_tool.inputSchema = {"type": "object"}

        fake_list_result: MagicMock = MagicMock()
        fake_list_result.tools = [fake_tool]

        mock_session: AsyncMock = AsyncMock()
        mock_session.list_tools = AsyncMock(return_value=fake_list_result)

        with patch.object(client, "_session") as mock_ctx:
            mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

            tools: list[dict[str, Any]] = await client.list_tools()

        assert len(tools) == 1
        assert tools[0]["name"] == "create_vsi"
        assert tools[0]["description"] == "Create a VSI"
