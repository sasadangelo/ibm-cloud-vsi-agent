# -----------------------------------------------------------------------------
# Copyright (c) 2026 Salvatore D'Angelo, Code4Projects
# Licensed under the MIT License. See LICENSE.md for details.
# -----------------------------------------------------------------------------
"""
Tests for src/tools/vsi_tools.py

Uses a mock MCPAdapter to avoid real MCP server calls.
"""
from typing import Any
from unittest.mock import AsyncMock
import pytest
from tools.vsi_tools import VSITools


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _make_adapter(**method_returns) -> AsyncMock:
    """
    Return a mock MCPAdapter.

    :param method_returns: keyword args mapping method names to return values.
                           Defaults to 'ok' for any method not specified.
    """
    adapter: AsyncMock = AsyncMock()
    adapter.list_vsi = AsyncMock(return_value=method_returns.get("list_vsi", []))
    adapter.start_vsi = AsyncMock(return_value=method_returns.get("start_vsi", "VSI started"))
    adapter.stop_vsi = AsyncMock(return_value=method_returns.get("stop_vsi", "VSI stopped"))
    adapter.create_vsi = AsyncMock(return_value=method_returns.get("create_vsi", {"id": "vsi-001"}))
    adapter.delete_vsi = AsyncMock(return_value=method_returns.get("delete_vsi", "VSI deleted"))
    return adapter


# ---------------------------------------------------------------------------
# list_vsi
# ---------------------------------------------------------------------------
class TestListVSI:
    @pytest.mark.asyncio
    async def test_list_vsi_returns_list(self) -> None:
        """list_vsi delegates to adapter.list_vsi with the resolved region."""
        fake_vsis: list[dict[str, str]] = [{"id": "vsi-001"}, {"id": "vsi-002"}]
        adapter: AsyncMock = _make_adapter(list_vsi=fake_vsis)
        tools: VSITools = VSITools(adapter=adapter)

        result: list[dict[str, Any]] = await tools.list_vsi(region="us-south")

        assert isinstance(result, list)
        assert len(result) == 2
        adapter.list_vsi.assert_called_once_with(region="us-south")

    @pytest.mark.asyncio
    async def test_list_vsi_uses_default_region(self) -> None:
        """list_vsi falls back to settings.ibmcloud_region when region is omitted."""
        adapter: AsyncMock = _make_adapter(list_vsi=[])
        tools: VSITools = VSITools(adapter=adapter)

        await tools.list_vsi()

        # The adapter must have been called with some region string (from settings)
        adapter.list_vsi.assert_called_once()
        call_kwargs = adapter.list_vsi.call_args[1]
        assert isinstance(call_kwargs.get("region"), str)
        assert call_kwargs["region"] != ""

    @pytest.mark.asyncio
    async def test_list_vsi_wraps_non_list_result(self) -> None:
        """list_vsi wraps a single dict result in a list."""
        adapter: AsyncMock = _make_adapter(list_vsi={"id": "vsi-001"})
        # Override to return a plain dict so VSITools must wrap it
        adapter.list_vsi = AsyncMock(return_value={"id": "vsi-001"})
        tools: VSITools = VSITools(adapter=adapter)

        result: list[dict[str, Any]] = await tools.list_vsi(region="us-south")

        assert isinstance(result, list)
        assert result[0]["id"] == "vsi-001"


# ---------------------------------------------------------------------------
# start_vsi
# ---------------------------------------------------------------------------


class TestStartVSI:
    @pytest.mark.asyncio
    async def test_start_vsi_calls_adapter(self) -> None:
        """start_vsi delegates to adapter.start_vsi and wraps the result."""
        adapter: AsyncMock = _make_adapter(start_vsi="VSI started successfully")
        tools: VSITools = VSITools(adapter=adapter)

        result: dict[str, Any] = await tools.start_vsi(vsi_id="vsi-001", region="us-south")

        assert result["status"] == "started"
        assert result["vsi_id"] == "vsi-001"
        adapter.start_vsi.assert_called_once_with(region="us-south", vsi_id="vsi-001")

    @pytest.mark.asyncio
    async def test_start_vsi_uses_default_region(self) -> None:
        """start_vsi falls back to settings.ibmcloud_region when region is omitted."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        await tools.start_vsi(vsi_id="vsi-001")

        call_kwargs = adapter.start_vsi.call_args[1]
        assert isinstance(call_kwargs.get("region"), str)
        assert call_kwargs["region"] != ""

    @pytest.mark.asyncio
    async def test_start_vsi_empty_id_raises(self) -> None:
        """start_vsi raises ValueError when vsi_id is empty."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        with pytest.raises(ValueError, match="vsi_id must not be empty"):
            await tools.start_vsi(vsi_id="")


# ---------------------------------------------------------------------------
# stop_vsi
# ---------------------------------------------------------------------------
class TestStopVSI:
    @pytest.mark.asyncio
    async def test_stop_vsi_calls_adapter(self):
        """stop_vsi delegates to adapter.stop_vsi and wraps the result."""
        adapter: AsyncMock = _make_adapter(stop_vsi="VSI stopped successfully")
        tools: VSITools = VSITools(adapter=adapter)

        result: dict[str, Any] = await tools.stop_vsi(vsi_id="vsi-001", region="us-south")

        assert result["status"] == "stopped"
        assert result["vsi_id"] == "vsi-001"
        adapter.stop_vsi.assert_called_once_with(region="us-south", vsi_id="vsi-001")

    @pytest.mark.asyncio
    async def test_stop_vsi_uses_default_region(self) -> None:
        """stop_vsi falls back to settings.ibmcloud_region when region is omitted."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        await tools.stop_vsi(vsi_id="vsi-001")

        call_kwargs = adapter.stop_vsi.call_args[1]
        assert isinstance(call_kwargs.get("region"), str)
        assert call_kwargs["region"] != ""

    @pytest.mark.asyncio
    async def test_stop_vsi_empty_id_raises(self) -> None:
        """stop_vsi raises ValueError when vsi_id is empty."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        with pytest.raises(ValueError, match="vsi_id must not be empty"):
            await tools.stop_vsi(vsi_id="")


# ---------------------------------------------------------------------------
# create_vsi
# ---------------------------------------------------------------------------
class TestCreateVSI:
    @pytest.mark.asyncio
    async def test_create_vsi_calls_adapter(self) -> None:
        """create_vsi resolves the template and delegates to adapter.create_vsi."""
        adapter: AsyncMock = _make_adapter(create_vsi={"id": "vsi-001", "status": "pending"})
        tools: VSITools = VSITools(adapter=adapter)

        result: dict[str, Any] = await tools.create_vsi(
            name="my-vsi",
            region="us-south",
            zone="us-south-1",
            vpc_id="vpc-123",
            subnet_id="subnet-456",
            image_id="image-789",
            ssh_key_ids=["ssh-key-123"],
        )

        assert result["status"] == "created"
        adapter.create_vsi.assert_called_once()
        call_kwargs = adapter.create_vsi.call_args[1]
        assert call_kwargs["region"] == "us-south"
        assert call_kwargs["vpc_id"] == "vpc-123"

    @pytest.mark.asyncio
    async def test_create_vsi_with_explicit_name(self) -> None:
        """create_vsi passes the explicit name to the adapter, overriding the template."""
        adapter: AsyncMock = _make_adapter(create_vsi={"id": "vsi-002"})
        tools: VSITools = VSITools(adapter=adapter)

        await tools.create_vsi(
            name="my-custom-vsi",
            region="us-south",
            zone="us-south-1",
            vpc_id="vpc-123",
            subnet_id="subnet-456",
            image_id="image-789",
            ssh_key_ids=["ssh-key-123"],
        )

        call_kwargs = adapter.create_vsi.call_args[1]
        assert call_kwargs["name"] == "my-custom-vsi"


# ---------------------------------------------------------------------------
# delete_vsi
# ---------------------------------------------------------------------------
class TestDeleteVSI:
    @pytest.mark.asyncio
    async def test_delete_vsi_calls_adapter(self):
        """delete_vsi delegates to adapter.delete_vsi and wraps the result."""
        adapter: AsyncMock = _make_adapter(delete_vsi="VSI deleted successfully")
        tools: VSITools = VSITools(adapter=adapter)

        result: dict[str, Any] = await tools.delete_vsi(vsi_id="vsi-001", region="us-south")

        assert result["status"] == "deleted"
        assert result["vsi_id"] == "vsi-001"
        adapter.delete_vsi.assert_called_once_with(region="us-south", vsi_id="vsi-001")

    @pytest.mark.asyncio
    async def test_delete_vsi_uses_default_region(self) -> None:
        """delete_vsi falls back to settings.ibmcloud_region when region is omitted."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        await tools.delete_vsi(vsi_id="vsi-001")

        call_kwargs = adapter.delete_vsi.call_args[1]
        assert isinstance(call_kwargs.get("region"), str)
        assert call_kwargs["region"] != ""

    @pytest.mark.asyncio
    async def test_delete_vsi_empty_id_raises(self) -> None:
        """delete_vsi raises ValueError when vsi_id is empty."""
        adapter: AsyncMock = _make_adapter()
        tools: VSITools = VSITools(adapter=adapter)

        with pytest.raises(ValueError, match="vsi_id must not be empty"):
            await tools.delete_vsi(vsi_id="")
