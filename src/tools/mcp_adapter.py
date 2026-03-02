# -----------------------------------------------------------------------------
# Copyright (c) 2026 Salvatore D'Angelo, Code4Projects
# Licensed under the MIT License. See LICENSE.md for details.
# -----------------------------------------------------------------------------
"""
MCP Adapter for IBM Cloud VSI Agent.

Provides a thin, typed wrapper around VSIMCPClient that maps each
MCP server tool (list_vsi, start_vsi, stop_vsi, create_vsi, delete_vsi)
to a dedicated async method with explicit parameters and structured logging.
"""
from typing import Any
from core import vsi_agent_config, LoggerManager
from tools.mcp_client import VSIMCPClient

log = LoggerManager.get_logger(name="MCPAdapter")


class MCPAdapter:
    """
    High-level adapter for the IBM Cloud VSI MCP Server.

    Each method corresponds to one tool exposed by the MCP server and
    forwards the call via VSIMCPClient using SSE transport.
    """

    def __init__(self, client: VSIMCPClient | None = None) -> None:
        """
        :param client: optional pre-configured VSIMCPClient;
                       if None, one is created from settings.
        """
        self._client = client or VSIMCPClient(
            transport="sse",
            server_url=vsi_agent_config.mcp_server.url,
            timeout=vsi_agent_config.mcp_server.timeout,
        )

    # ------------------------------------------------------------------
    # list_tools
    # ------------------------------------------------------------------

    async def list_tools(self) -> list[dict[str, Any]]:
        """
        List all tools available on the MCP server.

        :return: list of tool descriptors (name, description, input_schema)
        """
        log.info("Listing available MCP tools")
        return await self._client.list_tools()

    # ------------------------------------------------------------------
    # list_vsi
    # ------------------------------------------------------------------

    async def list_vsi(self, region: str) -> list[dict[str, Any]]:
        """
        List all Virtual Server Instances (VSIs) in the given IBM Cloud region.

        :param region: IBM Cloud region (e.g. 'us-south', 'us-east', 'eu-de')
        :return: list of VSI descriptors (id, name, status, zone, cpu, ram)
        """
        log.info(f"Calling MCP tool 'list_vsi' for region='{region}'")
        result = await self._client.call_tool(
            tool_name="list_vsi",
            arguments={"region": region},
        )
        return result if isinstance(result, list) else [result]

    # ------------------------------------------------------------------
    # start_vsi
    # ------------------------------------------------------------------

    async def start_vsi(self, region: str, vsi_id: str) -> str:
        """
        Start a specific Virtual Server Instance (VSI).

        :param region: IBM Cloud region (e.g. 'us-south', 'us-east', 'eu-de')
        :param vsi_id: the ID of the VSI to start
        :return: status message from the MCP server
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        log.info(f"Calling MCP tool 'start_vsi' for vsi_id='{vsi_id}' in region='{region}'")
        return await self._client.call_tool(
            tool_name="start_vsi",
            arguments={"region": region, "vsi_id": vsi_id},
        )

    # ------------------------------------------------------------------
    # stop_vsi
    # ------------------------------------------------------------------

    async def stop_vsi(self, region: str, vsi_id: str) -> str:
        """
        Stop a specific Virtual Server Instance (VSI).

        :param region: IBM Cloud region (e.g. 'us-south', 'us-east', 'eu-de')
        :param vsi_id: the ID of the VSI to stop
        :return: status message from the MCP server
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        log.info(f"Calling MCP tool 'stop_vsi' for vsi_id='{vsi_id}' in region='{region}'")
        return await self._client.call_tool(
            tool_name="stop_vsi",
            arguments={"region": region, "vsi_id": vsi_id},
        )

    # ------------------------------------------------------------------
    # create_vsi
    # ------------------------------------------------------------------

    async def create_vsi(
        self,
        region: str,
        name: str,
        zone: str,
        vpc_id: str,
        subnet_id: str,
        image_id: str,
        profile: str = "bx2-2x8",
        ssh_key_ids: list[str] | None = None,
        user_data: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a new Virtual Server Instance (VSI) in the given IBM Cloud region.

        :param region: IBM Cloud region (e.g. 'us-south', 'us-east', 'eu-de')
        :param name: name for the new VSI (lowercase alphanumeric and hyphens)
        :param zone: availability zone (e.g. 'us-east-1', 'eu-de-1')
        :param vpc_id: ID of the VPC in which to create the VSI
        :param subnet_id: ID of the subnet for the primary network interface
        :param image_id: ID of the OS image to use
        :param profile: VSI profile name (e.g. 'bx2-2x8' = 2 vCPU / 8 GB RAM)
        :param ssh_key_ids: list of SSH key IDs to inject into the VSI
        :param user_data: optional cloud-init user data script
        :return: dict with created VSI details (id, name, status, zone, cpu, ram)
        """
        log.info(
            f"Calling MCP tool 'create_vsi': name='{name}' region='{region}'" f" zone='{zone}' profile='{profile}'"
        )
        result = await self._client.call_tool(
            tool_name="create_vsi",
            arguments={
                "region": region,
                "name": name,
                "zone": zone,
                "vpc_id": vpc_id,
                "subnet_id": subnet_id,
                "image_id": image_id,
                "profile": profile,
                "ssh_key_ids": ssh_key_ids or [],
                "user_data": user_data,
            },
        )
        return result if isinstance(result, dict) else {"result": result}

    # ------------------------------------------------------------------
    # delete_vsi
    # ------------------------------------------------------------------

    async def delete_vsi(self, region: str, vsi_id: str) -> str:
        """
        Delete a specific Virtual Server Instance (VSI).

        The VSI must be in 'stopped' state before deletion.

        :param region: IBM Cloud region (e.g. 'us-south', 'us-east', 'eu-de')
        :param vsi_id: the ID of the VSI to delete
        :return: status message from the MCP server
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        log.info(f"Calling MCP tool 'delete_vsi' for vsi_id='{vsi_id}' in region='{region}'")
        return await self._client.call_tool(
            tool_name="delete_vsi",
            arguments={"region": region, "vsi_id": vsi_id},
        )
