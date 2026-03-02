"""
IBM Cloud VSI Agent - Main Entry Point.

Provides a CLI interface to interact with the VSI MCP Server.
Usage:
    python -m src.main list
    python -m src.main create --template small --name my-vsi
    python -m src.main start --id <vsi-id>
    python -m src.main stop --id <vsi-id>
    python -m src.main delete --id <vsi-id>
    python -m src.main tools
"""

import argparse
import asyncio
import json
import logging
import sys

from src.config import settings
from src.mcp_client import VSIMCPClient
from src.tools.vsi_tools import VSITools

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("vsi-agent")


# ---------------------------------------------------------------------------
# Async command handlers
# ---------------------------------------------------------------------------


async def cmd_list(tools: VSITools, args: argparse.Namespace) -> None:
    vsis = await tools.list_vsis(
        vpc_id=args.vpc_id or None,
        zone=args.zone or None,
    )
    _print_json(vsis)


async def cmd_create(tools: VSITools, args: argparse.Namespace) -> None:
    result = await tools.create_vsi(
        template=args.template,
        name=args.name or None,
        vpc_id=args.vpc_id or None,
        subnet_id=args.subnet_id or None,
        zone=args.zone or None,
        resource_group_id=args.resource_group_id or None,
    )
    _print_json(result)


async def cmd_start(tools: VSITools, args: argparse.Namespace) -> None:
    result = await tools.start_vsi(vsi_id=args.id)
    _print_json(result)


async def cmd_stop(tools: VSITools, args: argparse.Namespace) -> None:
    result = await tools.stop_vsi(vsi_id=args.id, force=args.force)
    _print_json(result)


async def cmd_delete(tools: VSITools, args: argparse.Namespace) -> None:
    result = await tools.delete_vsi(vsi_id=args.id)
    _print_json(result)


async def cmd_tools(client: VSIMCPClient, _args: argparse.Namespace) -> None:
    tool_list = await client.list_tools()
    _print_json(tool_list)


# ---------------------------------------------------------------------------
# CLI argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vsi-agent",
        description="IBM Cloud VSI Agent - MCP Client CLI",
    )
    parser.add_argument(
        "--server-url",
        default=settings.mcp_server_url,
        help=f"MCP server URL (default: {settings.mcp_server_url})",
    )
    parser.add_argument(
        "--transport",
        choices=["sse", "stdio"],
        default="sse",
        help="MCP transport mode (default: sse)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=settings.mcp_server_timeout,
        help=f"Tool call timeout in seconds (default: {settings.mcp_server_timeout})",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- list ---
    list_p = subparsers.add_parser("list", help="List all VSIs")
    list_p.add_argument("--vpc-id", dest="vpc_id", default="", help="Filter by VPC ID")
    list_p.add_argument("--zone", default="", help="Filter by zone")

    # --- create ---
    create_p = subparsers.add_parser("create", help="Create a VSI from a template")
    create_p.add_argument(
        "--template",
        choices=["small", "medium", "large"],
        default="small",
        help="VSI size template (default: small)",
    )
    create_p.add_argument("--name", default="", help="Override VSI name")
    create_p.add_argument("--vpc-id", dest="vpc_id", default="", help="Override VPC ID")
    create_p.add_argument("--subnet-id", dest="subnet_id", default="", help="Override Subnet ID")
    create_p.add_argument("--zone", default="", help="Override availability zone")
    create_p.add_argument(
        "--resource-group-id",
        dest="resource_group_id",
        default="",
        help="Override Resource Group ID",
    )

    # --- start ---
    start_p = subparsers.add_parser("start", help="Start a VSI")
    start_p.add_argument("--id", required=True, help="VSI instance ID")

    # --- stop ---
    stop_p = subparsers.add_parser("stop", help="Stop a VSI")
    stop_p.add_argument("--id", required=True, help="VSI instance ID")
    stop_p.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Force stop (hard power off)",
    )

    # --- delete ---
    delete_p = subparsers.add_parser("delete", help="Delete a VSI")
    delete_p.add_argument("--id", required=True, help="VSI instance ID")

    # --- tools ---
    subparsers.add_parser("tools", help="List available MCP tools on the server")

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


async def async_main(args: argparse.Namespace) -> int:
    client = VSIMCPClient(
        transport=args.transport,
        server_url=args.server_url,
        timeout=args.timeout,
    )
    tools = VSITools(client=client)

    try:
        if args.command == "list":
            await cmd_list(tools, args)
        elif args.command == "create":
            await cmd_create(tools, args)
        elif args.command == "start":
            await cmd_start(tools, args)
        elif args.command == "stop":
            await cmd_stop(tools, args)
        elif args.command == "delete":
            await cmd_delete(tools, args)
        elif args.command == "tools":
            await cmd_tools(client, args)
        else:
            logger.error("Unknown command: %s", args.command)
            return 1
    except Exception as exc:
        logger.error("Command '%s' failed: %s", args.command, exc)
        return 1

    return 0


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    exit_code = asyncio.run(async_main(args))
    sys.exit(exit_code)


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, default=str))


if __name__ == "__main__":
    main()

# Made with Bob
