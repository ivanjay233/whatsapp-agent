"""Tests for the WhatsApp client, models, webhook handler, and media manager."""

from __future__ import annotations

import json
from typing import Any, Dict
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from pydantic import ValidationError

from whatsapp_agent import (
    MessageType,
    WhatsAppAPIError,
    WhatsAppClient,
    WhatsAppClientError,
)
from whatsapp_agent.handler import WebhookHandler
from whatsapp_agent.media import MediaManager
from whatsapp_agent.models import (
    ContactObject,
    InteractiveObject,
    LanguageCode,
    LocationObject,
    MediaObject,
    MessageTemplate,
    SendMessageRequest,
    SendMessageResponse,
    TextObject,
    WebhookPayload,
)
from whatsapp_agent.templates import TemplateManager


# --- Fixtures ---

@pytest.fixture
def client() -> WhatsAppClient:
    """Create a WhatsAppClient with test credentials."""
    return WhatsAppClient(
        phone_number_id="123456789",
        access_token="test-token",
    )


@pytest.fixture
def mock_response() -> Dict[str, Any]:
    """Mock successful send message response."""
    return {
        "messaging_product": "whatsapp",
        "contacts": [{"input": "15551234567", "wa_id": "15551234567"}],
        "messages": [{"id": "wamid.test123"}],
    }


@pytest.fixture
def webhook_payload() -> Dict[str, Any]:
    """Sample incoming message webhook payload."""
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "123456789",
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "15551234567",
                                "phone_number_id": "123456789",
                            },
                            "contacts": [
                                {
                                    "profile": {"name": "Test User"},
                                    "wa_id": "15559876543",
                                }
                            ],
                            "messages": [
                                {
                                    "from": "15559876543",
                                    "id": "wamid.incoming123",
                                    "timestamp": "1717200000",
                                    "text": {"body": "Hello!"},
                                    "type": "text",
                                }
                            ],
                        },
                    }
                ],
            }
        ],
    }


# --- Model Tests ---


class TestModels:
    """Test Pydantic model validation."""

    def test_text_object_valid(self) -> None:
        """Test valid TextObject creation."""
        text = TextObject(body="Hello, world!")
        assert text.body == "Hello, world!"
        assert text.preview_url is False

    def test_text_object_max_length(self) -> None:
        """Test TextObject body max length (4096)."""
        with pytest.raises(ValidationError):
            TextObject(body="x" * 4097)

    def test_media_object_id_or_link(self) -> None:
        """Test MediaObject requires id or link."""
        with pytest.raises(ValidationError):
            MediaObject()

    def test_media_object_with_id(self) -> None:
        """Test MediaObject with id."""
        media = MediaObject(id="media123")
        assert media.id == "media123"

    def test_media_object_with_link(self) -> None:
        """Test MediaObject with link."""
        media = MediaObject(link="https://example.com/image.png")
        assert media.link == "https://example.com/image.png"

    def test_location_object(self) -> None:
        """Test LocationObject validation."""
        loc = LocationObject(latitude=37.7749, longitude=-122.4194)
        assert loc.latitude == 37.7749
        assert loc.longitude == -122.4194

    def test_location_out_of_range(self) -> None:
        """Test location bounds."""
        with pytest.raises(ValidationError):
            LocationObject(latitude=100.0, longitude=0.0)

    def test_send_message_request_text(self) -> None:
        """Test SendMessageRequest with text type."""
        request = SendMessageRequest(
            to="15551234567",
            type=MessageType.TEXT,
            text=TextObject(body="Hello"),
        )
        assert request.to == "15551234567"
        assert request.type == MessageType.TEXT
        assert request.text is not None

    def test_send_message_request_type_mismatch(self) -> None:
        """Test type/content mismatch validation."""
        with pytest.raises(ValidationError):
            SendMessageRequest(
                to="15551234567",
                type=MessageType.IMAGE,
                text=TextObject(body="Hello"),
            )

    def test_send_message_response(self) -> None:
        """Test SendMessageResponse parsing."""
        data = {
            "messaging_product": "whatsapp",
            "contacts": [{"input": "15551234567", "wa_id": "15551234567"}],
            "messages": [{"id": "wamid.abc123"}],
        }
        response = SendMessageResponse(**data)
        assert len(response.messages) == 1
        assert response.messages[0]["id"] == "wamid.abc123"

    def test_message_template(self) -> None:
        """Test MessageTemplate creation."""
        template = MessageTemplate(
            name="hello_world",
            language=LanguageCode.EN,
        )
        assert template.name == "hello_world"
        assert template.language == LanguageCode.EN

    def test_webhook_payload(self) -> None:
        """Test WebhookPayload parsing."""
        payload = WebhookPayload(
            object="whatsapp_business_account",
            entry=[
                {
                    "id": "123",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {"phone_number_id": "abc"},
                                "messages": [{"id": "msg1", "type": "text"}],
                            },
                        }
                    ],
                }
            ],
        )
        assert payload.object == "whatsapp_business_account"
        assert len(payload.entry) == 1
        assert len(payload.entry[0].changes) == 1

    def test_contact_object(self) -> None:
        """Test ContactObject creation."""
        contact = ContactObject(
            name={"formatted_name": "John Doe", "first_name": "John"},
            phones=[{"phone": "+15551234567", "type": "CELL"}],
        )
        assert contact.name.formatted_name == "John Doe"
        assert len(contact.phones) == 1

    def test_interactive_object_three_buttons_max(self) -> None:
        """Test InteractiveObject button limit (max 3)."""
        from whatsapp_agent.models import InteractiveAction, InteractiveBody, InteractiveButton

        with pytest.raises(ValidationError):
            InteractiveObject(
                type="button",
                body=InteractiveBody(text="Test"),
                action=InteractiveAction(
                    buttons=[
                        InteractiveButton(type="reply", title="A", id="a"),
                        InteractiveButton(type="reply", title="B", id="b"),
                        InteractiveButton(type="reply", title="C", id="c"),
                        InteractiveButton(type="reply", title="D", id="d"),
                    ]
                ),
            )


# --- Client Tests ---


class TestWhatsAppClient:
    """Test WhatsAppClient methods."""

    @pytest.mark.asyncio
    async def test_send_text(self, client: WhatsAppClient, mock_response: Dict[str, Any]) -> None:
        """Test sending a text message."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            result = await client.send_text(to="15551234567", body="Hello!")
            assert result.messages[0]["id"] == "wamid.test123"
            assert result.contacts[0]["wa_id"] == "15551234567"

    @pytest.mark.asyncio
    async def test_send_image(self, client: WhatsAppClient, mock_response: Dict[str, Any]) -> None:
        """Test sending an image message."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            result = await client.send_image(to="15551234567", media_id="img123", caption="Nice pic")
            assert result.messages[0]["id"] == "wamid.test123"

    @pytest.mark.asyncio
    async def test_send_location(self, client: WhatsAppClient, mock_response: Dict[str, Any]) -> None:
        """Test sending a location message."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            result = await client.send_location(
                to="15551234567", latitude=37.77, longitude=-122.42
            )
            assert result.messages[0]["id"] == "wamid.test123"

    @pytest.mark.asyncio
    async def test_send_template(self, client: WhatsAppClient, mock_response: Dict[str, Any]) -> None:
        """Test sending a template message."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            result = await client.send_template(
                to="15551234567", template_name="hello_world"
            )
            assert result.messages[0]["id"] == "wamid.test123"

    @pytest.mark.asyncio
    async def test_send_interactive_buttons(
        self, client: WhatsAppClient, mock_response: Dict[str, Any]
    ) -> None:
        """Test sending interactive buttons."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            buttons = [
                {"title": "Yes", "id": "yes"},
                {"title": "No", "id": "no"},
            ]
            result = await client.send_interactive_buttons(
                to="15551234567",
                body_text="Do you agree?",
                buttons=buttons,
                header_text="Confirm",
                footer_text="Reply within 24h",
            )
            assert result.messages[0]["id"] == "wamid.test123"

    @pytest.mark.asyncio
    async def test_api_error(self, client: WhatsAppClient) -> None:
        """Test API error handling."""
        error_response = {
            "error": {
                "message": "(#100) Invalid parameter",
                "type": "OAuthException",
                "code": 100,
            }
        }
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(400, json=error_response)
            with pytest.raises(WhatsAppAPIError) as exc_info:
                await client.send_text(to="invalid", body="test")
            assert exc_info.value.status_code == 400
            assert "Invalid parameter" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_mark_as_read(self, client: WhatsAppClient) -> None:
        """Test marking a message as read."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json={"success": True})
            result = await client.mark_as_read("wamid.msg123")
            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_health_check_success(self, client: WhatsAppClient) -> None:
        """Test health check returns True when API responds."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json={"id": "123"})
            result = await client.health_check()
            assert result is True

    @pytest.mark.asyncio
    async def test_health_check_failure(self, client: WhatsAppClient) -> None:
        """Test health check returns False on API error."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.side_effect = WhatsAppAPIError(
                401, {"error": {"message": "Invalid token"}}
            )
            result = await client.health_check()
            assert result is False

    @pytest.mark.asyncio
    async def test_send_document(self, client: WhatsAppClient, mock_response: Dict[str, Any]) -> None:
        """Test sending a document."""
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_response)
            result = await client.send_document(
                to="15551234567",
                media_id="doc123",
                caption="Report",
                filename="report.pdf",
            )
            assert result.messages[0]["id"] == "wamid.test123"

    @pytest.mark.asyncio
    async def test_context_manager(self, mock_response: Dict[str, Any]) -> None:
        """Test WhatsAppClient as async context manager."""
        async with WhatsAppClient(
            phone_number_id="123", access_token="test"
        ) as c:
            assert c.phone_number_id == "123"
            with patch.object(c._client, "request", new=AsyncMock()) as mock_request:
                mock_request.return_value = httpx.Response(200, json=mock_response)
                result = await c.send_text(to="15551234567", body="test")
                assert result.messages[0]["id"] == "wamid.test123"


# --- Webhook Handler Tests ---


class TestWebhookHandler:
    """Test WebhookHandler methods."""

    def test_verify_signature_valid(self) -> None:
        """Test signature verification with correct secret."""
        import hashlib
        import hmac

        handler = WebhookHandler(app_secret="mysecret")
        body = '{"test": "data"}'
        expected = hmac.new(
            b"mysecret", body.encode(), hashlib.sha256
        ).hexdigest()
        signature = f"sha256={expected}"
        assert handler.verify_webhook(body, signature) is True

    def test_verify_signature_invalid(self) -> None:
        """Test signature verification with wrong secret."""
        handler = WebhookHandler(app_secret="mysecret")
        body = '{"test": "data"}'
        signature = "sha256=invalid_signature_here"
        assert handler.verify_webhook(body, signature) is False

    def test_verify_signature_no_secret(self) -> None:
        """Test signature verification skips when no secret configured."""
        handler = WebhookHandler()
        assert handler.verify_webhook("body", "signature") is True

    def test_handle_verification_success(self) -> None:
        """Test webhook verification challenge success."""
        handler = WebhookHandler()
        result = handler.handle_verification_request(
            mode="subscribe",
            token="myverifytoken",
            challenge="123456789",
            verify_token="myverifytoken",
        )
        assert result == "123456789"

    def test_handle_verification_failure(self) -> None:
        """Test webhook verification challenge failure."""
        handler = WebhookHandler()
        result = handler.handle_verification_request(
            mode="subscribe",
            token="wrongtoken",
            challenge="123456789",
            verify_token="myverifytoken",
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_on_message_handler(self, webhook_payload: Dict[str, Any]) -> None:
        """Test message handler registration and dispatch."""
        handler = WebhookHandler()
        results = []

        @handler.on_message("text")
        async def handle_text(message: Dict[str, Any], **kwargs: Any) -> None:
            results.append(("text", message.get("text", {}).get("body", "")))

        await handler.process_payload(json.dumps(webhook_payload))
        assert len(results) == 1
        assert results[0] == ("text", "Hello!")

    @pytest.mark.asyncio
    async def test_wildcard_handler(self, webhook_payload: Dict[str, Any]) -> None:
        """Test wildcard '*' message handler catches all types."""
        handler = WebhookHandler()
        results = []

        @handler.on_message("*")
        async def catch_all(message: Dict[str, Any], **kwargs: Any) -> None:
            results.append(message.get("type", "unknown"))

        await handler.process_payload(json.dumps(webhook_payload))
        assert len(results) == 1
        assert results[0] == "text"

    @pytest.mark.asyncio
    async def test_fallback_handler(self, webhook_payload: Dict[str, Any]) -> None:
        """Test fallback handler when no type-specific handler exists."""
        handler = WebhookHandler()
        results = []

        @handler.fallback
        async def fallback(message: Dict[str, Any], **kwargs: Any) -> None:
            results.append(("fallback", message.get("type", "unknown")))

        await handler.process_payload(json.dumps(webhook_payload))
        assert len(results) == 1
        assert results[0] == ("fallback", "text")

    @pytest.mark.asyncio
    async def test_handler_error_isolated(self, webhook_payload: Dict[str, Any]) -> None:
        """Test that one handler error doesn't affect others."""
        handler = WebhookHandler()
        results = []

        @handler.on_message("text")
        async def failing_handler(**kwargs: Any) -> None:
            raise ValueError("Something broke!")

        @handler.on_message("text")
        async def working_handler(**kwargs: Any) -> None:
            results.append("success")

        await handler.process_payload(json.dumps(webhook_payload))
        assert len(results) == 1
        assert results[0] == "success"

    @pytest.mark.asyncio
    async def test_status_handler(self) -> None:
        """Test status update dispatching."""
        handler = WebhookHandler()
        results = []

        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "123",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {"phone_number_id": "abc"},
                                "statuses": [
                                    {
                                        "id": "wamid.status123",
                                        "status": "delivered",
                                        "timestamp": "1717200000",
                                        "recipient_id": "15551234567",
                                    }
                                ],
                            },
                        }
                    ],
                }
            ],
        }

        @handler.on_status("delivered")
        async def handle_delivered(status: Dict[str, Any], **kwargs: Any) -> None:
            results.append(("delivered", status["id"]))

        await handler.process_payload(json.dumps(payload))
        assert len(results) == 1
        assert results[0] == ("delivered", "wamid.status123")

    def test_get_routes_summary(self) -> None:
        """Test handler route summary."""
        handler = WebhookHandler()

        @handler.on_message("text")
        async def handle_text(**kwargs: Any) -> None: ...

        @handler.on_status("sent")
        async def handle_sent(**kwargs: Any) -> None: ...

        summary = handler.get_routes_summary()
        assert "text" in summary["message_handlers"]
        assert "sent" in summary["status_handlers"]


# --- Media Manager Tests ---


class TestMediaManager:
    """Test MediaManager methods."""

    @pytest.mark.asyncio
    async def test_upload_media(self, client: WhatsAppClient) -> None:
        """Test media upload."""
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(b"fake-png-content")
            tmp_path = f.name

        try:
            with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
                mock_request.return_value = httpx.Response(
                    200, json={"id": "media123"}
                )
                mgr = MediaManager(client)
                result = await mgr.upload_media(tmp_path)
                assert result["id"] == "media123"
        finally:
            import os
            os.unlink(tmp_path)

    @pytest.mark.asyncio
    async def test_upload_media_file_not_found(self, client: WhatsAppClient) -> None:
        """Test upload with non-existent file."""
        mgr = MediaManager(client)
        with pytest.raises(FileNotFoundError):
            await mgr.upload_media("/nonexistent/file.png")

    def test_get_supported_formats(self, client: WhatsAppClient) -> None:
        """Test supported formats listing."""
        mgr = MediaManager(client)
        formats = mgr.get_supported_formats()
        assert "image/jpeg" in formats
        assert "application/pdf" in formats

    @pytest.mark.asyncio
    async def test_download_media(self, client: WhatsAppClient) -> None:
        """Test media download."""
        mgr = MediaManager(client)

        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            # First call: get_media_url
            mock_request.return_value = httpx.Response(
                200, json={"url": "https://example.com/media", "id": "media123"}
            )

            # Need to patch the second HTTP call for download
            with patch("httpx.AsyncClient.get", new=AsyncMock()) as mock_get:
                mock_response = httpx.Response(200, content=b"fake-media-data")
                mock_get.return_value = mock_response

                data = await mgr.download_media("media123")
                assert data == b"fake-media-data"


# --- Template Manager Tests ---


class TestTemplateManager:
    """Test TemplateManager methods."""

    @pytest.mark.asyncio
    async def test_list_templates(self, client: WhatsAppClient) -> None:
        """Test listing templates."""
        mock_result = {
            "data": [
                {
                    "id": "tmpl1",
                    "name": "hello_world",
                    "status": "APPROVED",
                    "category": "UTILITY",
                    "language": "en",
                }
            ]
        }
        mgr = TemplateManager(client)
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json=mock_result)
            result = await mgr.list_templates(limit=10)
            assert len(result["data"]) == 1
            assert result["data"][0]["name"] == "hello_world"

    @pytest.mark.asyncio
    async def test_create_template(self, client: WhatsAppClient) -> None:
        """Test creating a template."""
        mgr = TemplateManager(client)
        components = [
            {
                "type": "BODY",
                "text": "Hello {{1}}!",
                "parameters": [{"type": "text", "text": "World"}],
            }
        ]
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json={"id": "new_tmpl", "name": "greeting"})
            result = await mgr.create_template(
                name="greeting",
                category="UTILITY",
                components=components,
            )
            assert result["name"] == "greeting"

    @pytest.mark.asyncio
    async def test_delete_template(self, client: WhatsAppClient) -> None:
        """Test deleting a template."""
        mgr = TemplateManager(client)
        with patch.object(client._client, "request", new=AsyncMock()) as mock_request:
            mock_request.return_value = httpx.Response(200, json={"success": True})
            result = await mgr.delete_template("tmpl123")
            assert result["success"] is True
