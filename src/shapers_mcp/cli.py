"""CLI entry point for the Shapers MCP stdio bridge."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Sequence

from . import DEFAULT_MCP_URL, __version__
from .bridge import StreamableHTTPBridge


def build_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="shapers-mcp",
        description="Stdio bridge for the Shapers Streamable HTTP MCP server.",
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("SHAPERS_MCP_URL") or DEFAULT_MCP_URL,
        help=f"Remote Shapers MCP endpoint URL (default: {DEFAULT_MCP_URL})",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("SHAPERS_API_KEY"),
        help="Shapers API key sent via X-API-Key (default: $SHAPERS_API_KEY)",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("SHAPERS_ACCESS_TOKEN"),
        help="OAuth bearer token sent via Authorization (default: $SHAPERS_ACCESS_TOKEN)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="HTTP request timeout in seconds (default: 120.0)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the stdio bridge until EOF or interrupt."""
    args = build_parser().parse_args(argv)
    bridge = StreamableHTTPBridge(
        url=args.url,
        api_key=args.api_key,
        bearer_token=args.token,
        timeout=args.timeout,
    )
    try:
        bridge.serve_stdio(sys.stdin, sys.stdout, sys.stderr)
    except KeyboardInterrupt:
        return 0
    return 0
