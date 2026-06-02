"""Command-line interface for WhatsApp Business API operations."""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import click
import yaml
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .client import WhatsAppClient
from .media import MediaManager
from .templates import TemplateManager

console = Console()
logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False) -> None:
    """Configure logging with Rich handler."""
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True)],
    )


def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        console.print(f"[red]Config file not found: {config_path}[/red]")
        sys.exit(1)

    with open(path) as f:
        config = yaml.safe_load(f)

    required = ["phone_number_id", "access_token"]
    missing = [k for k in required if k not in config]
    if missing:
        console.print(f"[red]Missing required config keys: {', '.join(missing)}[/red]")
        sys.exit(1)

    return config


async def get_client(config: Dict[str, Any]) -> WhatsAppClient:
    """Create an authenticated WhatsAppClient from config."""
    return WhatsAppClient(
        phone_number_id=config["phone_number_id"],
        access_token=config["access_token"],
        api_version=config.get("api_version", "v18.0"),
        timeout=config.get("timeout", 30),
    )


@click.group()
@click.option("--config", "-c", default="config.yaml", help="Config file path")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
@click.pass_context
def cli(ctx: click.Context, config: str, verbose: bool) -> None:
    """WhatsApp Business API CLI tool.

    Send messages, manage templates, and monitor account status.
    """
    setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config


@cli.command()
@click.argument("to")
@click.argument("message")
@click.option("--preview-url", is_flag=True, help="Show URL preview")
@click.pass_context
def send_text(ctx: click.Context, to: str, message: str, preview_url: bool) -> None:
    """Send a text message to a phone number."""

    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            result = await client.send_text(to, message, preview_url=preview_url)
            msg_id = result.messages[0]["id"] if result.messages else "unknown"
            console.print(f"[green]Message sent![/green] ID: {msg_id}")

    asyncio.run(_run())


@cli.command()
@click.argument("to")
@click.argument("media_id")
@click.option("--caption", "-c", help="Image caption")
@click.pass_context
def send_image(ctx: click.Context, to: str, media_id: str, caption: Optional[str]) -> None:
    """Send an image message."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            result = await client.send_image(to, media_id=media_id, caption=caption)
            msg_id = result.messages[0]["id"] if result.messages else "unknown"
            console.print(f"[green]Image sent![/green] ID: {msg_id}")

    asyncio.run(_run())


@cli.command()
@click.argument("to")
@click.argument("template_name")
@click.option("--language", "-l", default="en", help="Template language")
@click.option("--components", "-comp", help="Template components as JSON string")
@click.pass_context
def send_template(
    ctx: click.Context,
    to: str,
    template_name: str,
    language: str,
    components: Optional[str],
) -> None:
    """Send a message template."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        parsed_components = None
        if components:
            try:
                parsed_components = json.loads(components)
            except json.JSONDecodeError:
                console.print("[red]Invalid JSON for --components[/red]")
                sys.exit(1)

        async with await get_client(config) as client:
            result = await client.send_template(
                to, template_name, language=language, components=parsed_components
            )
            msg_id = result.messages[0]["id"] if result.messages else "unknown"
            console.print(f"[green]Template sent![/green] ID: {msg_id}")

    asyncio.run(_run())


@cli.group()
def templates() -> None:
    """Manage message templates."""
    pass


@templates.command(name="list")
@click.option("--limit", default=20, help="Max templates to return")
@click.option("--status", help="Filter by status")
@click.pass_context
def list_templates(ctx: click.Context, limit: int, status: Optional[str]) -> None:
    """List all message templates."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            mgr = TemplateManager(client)
            result = await mgr.list_templates(limit=limit, status=status)

        data = result.get("data", [])
        if not data:
            console.print("[yellow]No templates found.[/yellow]")
            return

        table = Table(title=f"Templates ({len(data)})")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Status", style="yellow")
        table.add_column("Category", style="blue")
        table.add_column("Language")

        for t in data:
            table.add_row(
                t.get("id", ""),
                t.get("name", ""),
                t.get("status", ""),
                t.get("category", ""),
                t.get("language", ""),
            )
        console.print(table)

    asyncio.run(_run())


@templates.command(name="create")
@click.argument("name")
@click.argument("category", type=click.Choice(["UTILITY", "MARKETING", "AUTHENTICATION"]))
@click.argument("components_json")
@click.option("--language", "-l", default="en")
@click.pass_context
def create_template(
    ctx: click.Context,
    name: str,
    category: str,
    components_json: str,
    language: str,
) -> None:
    """Create a new message template.

    COMPONENTS_JSON should be a JSON string of template components.
    """
    async def _run() -> None:
        try:
            components = json.loads(components_json)
        except json.JSONDecodeError:
            console.print("[red]Invalid JSON for components[/red]")
            sys.exit(1)

        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            mgr = TemplateManager(client)
            result = await mgr.create_template(name, category, components, language=language)
            console.print(f"[green]Template created![/green]")
            console.print(json.dumps(result, indent=2))

    asyncio.run(_run())


@templates.command(name="delete")
@click.argument("template_id")
@click.pass_context
def delete_template(ctx: click.Context, template_id: str) -> None:
    """Delete a message template."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            mgr = TemplateManager(client)
            result = await mgr.delete_template(template_id)
            console.print(f"[green]Template deleted: {template_id}[/green]")

    asyncio.run(_run())


@cli.command()
@click.argument("media_id")
@click.option("--output", "-o", help="Output file path")
@click.pass_context
def download(ctx: click.Context, media_id: str, output: Optional[str]) -> None:
    """Download media by ID."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            mgr = MediaManager(client)
            data = await mgr.download_media(media_id, output_path=output)
            if not output:
                console.print(f"Downloaded {len(data)} bytes")
            else:
                console.print(f"[green]Downloaded to {output}[/green]")

    asyncio.run(_run())


@cli.command()
@click.argument("file_path")
@click.pass_context
def upload(ctx: click.Context, file_path: str) -> None:
    """Upload media file."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            mgr = MediaManager(client)
            result = await mgr.upload_media(file_path)
            console.print(f"[green]Uploaded![/green] ID: {result.get('id')}")

    asyncio.run(_run())


@cli.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Check API connectivity and account status."""
    async def _run() -> None:
        config = load_config(ctx.obj["config_path"])
        async with await get_client(config) as client:
            healthy = await client.health_check()
            if healthy:
                console.print(Panel("[green]✓ API is healthy[/green]", title="Status"))
            else:
                console.print(Panel("[red]✗ API is unreachable[/red]", title="Status"))

    asyncio.run(_run())


@cli.command()
@click.option("--port", default=8080, help="Server port")
@click.pass_context
def webhook(ctx: click.Context, port: int) -> None:
    """Start a webhook listener server.

    Requires aiohttp or fastapi/uvicorn to be installed.
    """
    console.print("[yellow]Webhook server requires additional setup.[/yellow]")
    console.print("Run with: uvicorn or aiohttp-based server wrapper.")
    console.print(f"Webhook URL: http://your-domain.com:{port}/webhook")


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
