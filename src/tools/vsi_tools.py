# -----------------------------------------------------------------------------
# Copyright (c) 2026 Salvatore D'Angelo, Code4Projects
# Licensed under the MIT License. See LICENSE.md for details.
# -----------------------------------------------------------------------------
"""
VSI Tool wrappers for the IBM Cloud VSI MCP Client.

Each method maps to one MCP tool exposed by the VSI MCP Server via MCPAdapter:
  - create_vsi  → create a new VSI from a named template
  - delete_vsi  → delete a VSI by ID
  - list_vsi    → list all VSIs in the given region
  - start_vsi   → start a stopped VSI
  - stop_vsi    → stop a running VSI
"""
from typing import Any, TYPE_CHECKING

from src.core import LoggerManager
from src.tools.mcp_adapter import MCPAdapter

if TYPE_CHECKING:
    from src.core.config import AppSettings

log = LoggerManager.get_logger(name="VSITools")


def _get_config() -> "AppSettings":
    """Lazy import of vsi_agent_config to avoid Pydantic validation at import time."""
    from src.core.config import vsi_agent_config

    return vsi_agent_config


class VSITools:
    """
    High-level VSI operations backed by the MCP Server.

    Delegates all MCP communication to MCPAdapter and adds business logic
    such as template resolution and default values from settings.
    All methods are async and return plain Python dicts/lists.
    """

    def __init__(self, adapter: MCPAdapter | None = None) -> None:
        """
        :param adapter: optional pre-configured MCPAdapter;
                        if None, one is created from settings.
        """
        self._adapter = adapter or MCPAdapter()

    # ------------------------------------------------------------------
    # list_vsi
    # ------------------------------------------------------------------
    async def list_vsi(
        self,
        region: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        List all VSIs in the given IBM Cloud region.

        :param region: IBM Cloud region (defaults to vsi_agent_config.ibm_cloud_config.region in config.yaml)
        :return: list of VSI descriptors (id, name, status, zone, cpu, ram)
        """
        resolved_region: str = region or _get_config().ibm_cloud_config.region
        log.info(f"Listing VSIs in region='{resolved_region}'")
        result: list[dict[str, Any]] = await self._adapter.list_vsi(region=resolved_region)
        return result if isinstance(result, list) else [result]

    # ------------------------------------------------------------------
    # start_vsi
    # ------------------------------------------------------------------
    async def start_vsi(
        self,
        vsi_id: str,
        region: str | None = None,
    ) -> dict[str, Any]:
        """
        Start a stopped VSI.

        :param vsi_id: IBM Cloud VSI instance ID
        :param region: IBM Cloud region (defaults to vsi_agent_config.ibm_cloud_config.region in config.yaml)
        :return: dict with start status and MCP server message
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        resolved_region: str = region or _get_config().ibm_cloud_config.region
        log.info(f"Starting VSI id='{vsi_id}' in region='{resolved_region}'")
        result: str = await self._adapter.start_vsi(
            region=resolved_region,
            vsi_id=vsi_id,
        )
        return {"status": "started", "vsi_id": vsi_id, "result": result}

    # ------------------------------------------------------------------
    # stop_vsi
    # ------------------------------------------------------------------
    async def stop_vsi(
        self,
        vsi_id: str,
        region: str | None = None,
    ) -> dict[str, Any]:
        """
        Stop a running VSI.

        :param vsi_id: IBM Cloud VSI instance ID
        :param region: IBM Cloud region (defaults to vsi_agent_config.ibm_cloud_config.region in config.yaml)
        :return: dict with stop status and MCP server message
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        resolved_region: str = region or _get_config().ibm_cloud_config.region
        log.info(f"Stopping VSI id='{vsi_id}' in region='{resolved_region}'")
        result = await self._adapter.stop_vsi(
            region=resolved_region,
            vsi_id=vsi_id,
        )
        return {"status": "stopped", "vsi_id": vsi_id, "result": result}

    # ------------------------------------------------------------------
    # create_vsi
    # ------------------------------------------------------------------
    async def create_vsi(
        self,
        name: str,
        vpc_id: str,
        subnet_id: str,
        image_id: str,
        ssh_key_ids: list[str],
        user_data: str | None = None,
        region: str | None = None,
        zone: str | None = None,
        profile: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a new VSI using a named template.

        Resolves the template locally (substituting VPC, subnet, zone and
        resource group placeholders), then delegates to MCPAdapter.create_vsi().

        :param name: optional explicit VSI name (overrides template name)
        :param region: IBM Cloud region (defaults to vsi_agent_config.ibm_cloud_config.region in config.yaml)
        :param profile: Machine profile (defaults to vsi_agent_config.ibm_cloud_config.zone in config.yaml)
        :param zone: availability zone (defaults to vsi_agent_config.ibm_cloud_config.profile in config.yaml)
        :param vpc_id: VPC ID (defaults to settings.ibmcloud_vpc_id)
        :param subnet_id: Subnet ID (defaults to settings.ibmcloud_subnet_id)
        :param resource_group_id: resource group ID (defaults to settings)
        :param ssh_key_ids: list of SSH key IDs to inject into the VSI
        :param user_data: optional cloud-init user data script
        :param overrides: additional fields to override in the resolved template
        :return: dict with created VSI details
        """
        config = _get_config()
        resolved_region: str = region or config.ibm_cloud_config.region
        resolved_zone: str = zone or config.ibm_cloud_config.zone
        resolved_profile: str = profile or config.ibm_cloud_config.profile
        log.info(f"Creating VSI with name='{name}', region='{resolved_region}', zone: '{resolved_zone}'")
        result: dict[str, Any] = await self._adapter.create_vsi(
            name=name,
            region=resolved_region,
            zone=resolved_zone,
            vpc_id=vpc_id,
            subnet_id=subnet_id,
            image_id=image_id,
            profile=resolved_profile,
            ssh_key_ids=ssh_key_ids,
            user_data=user_data,
        )
        return {"status": "created", "result": result}

    # ------------------------------------------------------------------
    # delete_vsi
    # ------------------------------------------------------------------
    async def delete_vsi(
        self,
        vsi_id: str,
        region: str | None = None,
    ) -> dict[str, Any]:
        """
        Delete a VSI by its ID.

        The VSI must be in 'stopped' state before deletion.

        :param vsi_id: IBM Cloud VSI instance ID
        :param region: IBM Cloud region (defaults to vsi_agent_config.ibm_cloud_config.region in config.yaml)
        :return: dict with deletion status and MCP server message
        """
        if not vsi_id:
            raise ValueError("vsi_id must not be empty")

        resolved_region: str = region or _get_config().ibm_cloud_config.region
        log.info(f"Deleting VSI id='{vsi_id}' in region='{resolved_region}'")
        result: str = await self._adapter.delete_vsi(
            region=resolved_region,
            vsi_id=vsi_id,
        )
        return {"status": "deleted", "vsi_id": vsi_id, "result": result}
