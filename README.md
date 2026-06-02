<h1 align="center">🤖 WhatsApp Agent</h1>

<p align="center">
  <em>WhatsApp Business API toolkit for AI agent integration</em>
</p>

<p align="center">
  <a href="https://github.com/ivanjay233/whatsapp-agent/actions">
    <img src="https://github.com/ivanjay233/whatsapp-agent/actions/workflows/ci.yml/badge.svg" alt="CI">
  </a>
  <a href="https://pypi.org/project/whatsapp-agent/">
    <img src="https://img.shields.io/pypi/v/whatsapp-agent" alt="PyPI">
  </a>
  <a href="https://pypi.org/project/whatsapp-agent/">
    <img src="https://img.shields.io/pypi/pyversions/whatsapp-agent" alt="Python Versions">
  </a>
  <a href="https://github.com/ivanjay233/whatsapp-agent/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-blue" alt="License">
  </a>
</p>

---

## ✨ Features

- **📨 Multi-format Messaging** — Send text, images, audio, video, documents, locations, and interactive buttons
- **📋 Message Templates** — Full CRUD for pre-approved templates (UTILITY, MARKETING, AUTHENTICATION)
- **🔗 Webhook Handler** — Signature verification, message routing, and status updates with decorator-based handlers
- **📁 Media Management** — Upload, download, and delete media files with built-in validation
- **🖥️ CLI Interface** — Send messages, manage templates, and check API status from the terminal
- **🎯 Pydantic Models** — Type-safe request/response models with automatic validation
- **📦 Zero Heavy Dependencies** — Built on httpx, click, rich, pydantic, and pyyaml

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Usage Guide](#-usage-guide)
- [API Overview](#-api-overview)
- [CLI Reference](#-cli-reference)
- [Webhook Integration](#-webhook-integration)
- [Examples](#-examples)
- [Contributing](#-contributing)
- [License](#-license)

## 🚀 Quick Start

### Installation

```bash
pip install whatsapp-agent
```

### Configuration

1. **Get your credentials** from the [Meta Business Platform](https://business.facebook.com/):
   - Phone Number ID
   - Permanent Access Token

2. **Create a config file** (`config.yaml`):

```yaml
phone_number_id: "YOUR_PHONE_NUMBER_ID"
access_token: "YOUR_ACCESS_TOKEN"
api_version: "v18.0"
```

3. **Send your first message:**

```python
import asyncio
from whatsapp_agent import WhatsAppClient

async def main():
    async with WhatsAppClient(
        phone_number_id="YOUR_PHONE_NUMBER_ID",
        access_token="YOUR_ACCESS_TOKEN",
    ) as client:
        result = await client.send_text(
            to="15551234567",
            body="Hello from WhatsApp Agent! 🚀",
        )
        print(f"Sent! Message ID: {result.messages[0]['id']}")

asyncio.run(main())
```

Or use the CLI:

```bash
whatsapp-agent -c config.yaml send-text 15551234567 "Hello!"
```

## 📖 Usage Guide

### Sending Messages

```python
# Text message
await client.send_text(to="15551234567", body="Hello!", preview_url=True)

# Image
await client.send_image(to="15551234567", media_id="media123", caption="Nice photo")

# Document
await client.send_document(to="15551234567", link="https://example.com/report.pdf",
                           caption="Monthly Report", filename="report.pdf")

# Location
await client.send_location(to="15551234567", latitude=37.7749, longitude=-122.4194,
                           name="San Francisco", address="CA, USA")

# Interactive buttons
await client.send_interactive_buttons(
    to="15551234567",
    body_text="Would you like to proceed?",
    buttons=[
        {"title": "Yes ✅", "id": "confirm"},
        {"title": "No ❌", "id": "cancel"},
    ],
    header_text="Confirmation",
    footer_text="Tap to respond",
)

# Template message
await client.send_template(
    to="15551234567",
    template_name="hello_world",
    language="en",
)
```

### Message Templates

```python
from whatsapp_agent import WhatsAppClient
from whatsapp_agent.templates import TemplateManager

async with WhatsAppClient(...) as client:
    mgr = TemplateManager(client)

    # List templates
    templates = await mgr.list_templates(status="APPROVED")

    # Create template
    components = [
        {
            "type": "BODY",
            "text": "Hello {{1}}! Your order #{{2}} is confirmed.",
        }
    ]
    result = await mgr.create_template(
        name="order_confirmation",
        category="UTILITY",
        components=components,
    )

    # Delete template
    await mgr.delete_template("template_id")
```

### Media Management

```python
from whatsapp_agent import WhatsAppClient
from whatsapp_agent.media import MediaManager

async with WhatsAppClient(...) as client:
    mgr = MediaManager(client)

    # Upload
    result = await mgr.upload_media("path/to/image.png")
    media_id = result["id"]

    # Download
    data = await mgr.download_media(media_id, output_path="downloaded.png")

    # Delete
    await mgr.delete_media(media_id)
```

## 📡 API Overview

### WhatsAppClient

| Method | Description |
|--------|-------------|
| `send_text()` | Send plain text message |
| `send_image()` | Send image with optional caption |
| `send_audio()` | Send audio clip |
| `send_video()` | Send video with caption |
| `send_document()` | Send document file |
| `send_location()` | Send map location |
| `send_interactive_buttons()` | Send reply button message |
| `send_template()` | Send pre-approved template |
| `mark_as_read()` | Mark message as read |
| `health_check()` | Verify API connectivity |

### WebhookHandler

| Method | Description |
|--------|-------------|
| `on_message()` | Register handler for specific message types |
| `on_status()` | Register handler for delivery status updates |
| `fallback()` | Register fallback for unmatched messages |
| `verify_webhook()` | Verify X-Hub-Signature-256 |
| `handle_verification_request()` | Handle webhook challenge |
| `process_payload()` | Parse and dispatch webhook payload |

### TemplateManager

| Method | Description |
|--------|-------------|
| `list_templates()` | List templates with pagination |
| `create_template()` | Create new message template |
| `get_template()` | Get template by ID |
| `update_template()` | Update existing template |
| `delete_template()` | Delete template by ID or name |

### MediaManager

| Method | Description |
|--------|-------------|
| `upload_media()` | Upload file to WhatsApp servers |
| `download_media()` | Download media by ID |
| `get_media_url()` | Get download URL for media |
| `delete_media()` | Delete uploaded media |

## 💻 CLI Reference

```bash
# Send messages
whatsapp-agent -c config.yaml send-text <phone> <message> [--preview-url]
whatsapp-agent -c config.yaml send-image <phone> <media-id> [--caption]
whatsapp-agent -c config.yaml send-template <phone> <template> [--language]

# Manage templates
whatsapp-agent -c config.yaml templates list [--status] [--limit]
whatsapp-agent -c config.yaml templates create <name> <category> <components-json>
whatsapp-agent -c config.yaml templates delete <template-id>

# Media operations
whatsapp-agent -c config.yaml upload <file-path>
whatsapp-agent -c config.yaml download <media-id> [--output]

# Utilities
whatsapp-agent -c config.yaml status
whatsapp-agent -c config.yaml webhook [--port]
```

## 🔌 Webhook Integration

```python
from whatsapp_agent import WebhookHandler, WhatsAppClient

handler = WebhookHandler(app_secret="your-app-secret")
client = WhatsAppClient(phone_number_id="...", access_token="...")

@handler.on_message("text")
async def on_text(message, phone_number_id, contacts):
    """Reply to incoming text messages."""
    sender = message["from"]
    text = message["text"]["body"]
    print(f"Received from {sender}: {text}")

    # Auto-reply
    await client.send_text(to=sender, body=f"You said: {text}")

@handler.on_message("interactive")
async def on_button_reply(message, **kwargs):
    """Handle button replies."""
    button_reply = message["interactive"]["button_reply"]
    print(f"Button pressed: {button_reply['id']}")

@handler.on_status("delivered")
async def on_delivered(status, **kwargs):
    """Track delivery status."""
    print(f"Message {status['id']} delivered to {status['recipient_id']}")

@handler.fallback
async def fallback(message, **kwargs):
    """Handle unknown message types."""
    print(f"Unknown message type: {message.get('type')}")
```

### Webhook Verification (GET)

```python
# In your webhook endpoint:
@app.get("/webhook")
async def verify_webhook(request):
    mode = request.query.get("hub.mode")
    token = request.query.get("hub.verify_token")
    challenge = request.query.get("hub.challenge")

    result = handler.handle_verification_request(
        mode, token, challenge, verify_token="your-verify-token"
    )
    if result:
        return {"challenge": int(result)}
    return {"error": "Verification failed"}, 403
```

## 📦 Examples

See the [`examples/`](examples/) directory for runnable examples:

```bash
# Copy and configure
cp examples/config.yaml.example config.yaml
# Edit config.yaml with your credentials

# Run the example
python -m examples.send_message +15551234567 "Hello!"
```

## 🧪 Testing

```bash
make test        # Run all tests
make lint        # Check code style
make format      # Auto-format code
```

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
