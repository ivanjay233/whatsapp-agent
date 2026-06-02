"""Example: Send a WhatsApp message using the whatsapp-agent library.

Prerequisites:
    1. Copy config.yaml.example to config.yaml and fill in credentials.
    2. Install the package: pip install -e .

Usage:
    python -m examples.send_message --help
    python -m examples.send_message +1234567890 "Hello from WhatsApp Agent!"
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import yaml


def load_config() -> dict:
    """Load config from examples/config.yaml or root config.yaml."""
    paths = [
        Path(__file__).parent / "config.yaml",
        Path.cwd() / "config.yaml",
    ]
    for path in paths:
        if path.exists():
            with open(path) as f:
                return yaml.safe_load(f)
    print("Error: config.yaml not found. Copy config.yaml.example to config.yaml", file=sys.stderr)
    sys.exit(1)


async def main() -> None:
    """Run the example."""
    config = load_config()

    # Import here to allow docstring to be read without deps
    from whatsapp_agent import WhatsAppClient, MessageType

    # Either use command-line args or defaults
    recipient = sys.argv[1] if len(sys.argv) > 1 else config.get("default_recipient", "PHONE_NUMBER")
    message = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "Hello from WhatsApp Agent! 🚀"

    if recipient == "PHONE_NUMBER":
        print("Usage: python -m examples.send_message <phone> <message>")
        print("   or: set default_recipient in config.yaml")
        sys.exit(1)

    async with WhatsAppClient(
        phone_number_id=config["phone_number_id"],
        access_token=config["access_token"],
    ) as client:
        result = await client.send_text(to=recipient, body=message, preview_url=True)
        msg_id = result.messages[0]["id"] if result.messages else "unknown"
        print(f"✅ Message sent to {recipient}")
        print(f"   Message ID: {msg_id}")
        print(f"   Response: {json.dumps(result.model_dump(), indent=2)}")


if __name__ == "__main__":
    asyncio.run(main())
