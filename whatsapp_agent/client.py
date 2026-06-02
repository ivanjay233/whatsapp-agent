"""WhatsApp Cloud API client for sending messages and managing conversations."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import httpx

from .models import (
    ContactObject,
    InteractiveAction,
    InteractiveBody,
    InteractiveButton,
    InteractiveFooter,
    InteractiveHeader,
    InteractiveObject,
    LanguageCode,
    LocationObject,
    MediaObject,
    MessageTemplate,
    MessageType,
    SendMessageRequest,
    SendMessageResponse,
    TemplateComponent,
    TextObject,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://graph.facebook.com/v18.0"


class WhatsAppClientError(Exception):
    """Base exception for WhatsApp API client errors."""


class WhatsAppAPIError(WhatsAppClientError):
    """Raised when the WhatsApp API returns an error response."""

    def __init__(self, status_code: int, body: Dict[str, Any]) -> None:
        self.status_code = status_code
        self.body = body
        error_info = body.get("error", {})
        message = error_info.get("message", "Unknown API error")
        super().__init__(f"[{status_code}] {message}")


class WhatsAppClient:
    """Client for the WhatsApp Cloud API.

    Args:
        phone_number_id: WhatsApp Business phone number ID.
        access_token: Permanent access token for API authentication.
        api_version: API version string (default: v18.0).
        timeout: HTTP request timeout in seconds (default: 30).
    """

    def __init__(
        self,
        phone_number_id: str,
        access_token: str,
        api_version: str = "v18.0",
        timeout: int = 30,
    ) -> None:
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self.base_url = f"https://graph.facebook.com/{api_version}"
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
        )

    async def __aenter__(self) -> WhatsAppClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self._client.aclose()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    def _build_message_url(self) -> str:
        return f"/{self.phone_number_id}/messages"

    def _build_media_url(self, media_id: str) -> str:
        return f"/{media_id}"

    def _build_upload_url(self) -> str:
        return f"/{self.phone_number_id}/media"

    def _build_template_url(self) -> str:
        return f"/{self.phone_number_id}/message_templates"

    async def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make an HTTP request to the WhatsApp API."""
        headers = {"Authorization": f"Bearer {self.access_token}"}

        if files:
            headers.pop("Content-Type", None)
            response = await self._client.request(
                method, path, data=data, params=params, files=files, headers=headers
            )
        else:
            response = await self._client.request(
                method, path, json=data, params=params, headers=headers
            )

        if response.status_code >= 400:
            try:
                body = response.json()
            except (json.JSONDecodeError, ValueError):
                body = {"error": {"message": response.text}}
            raise WhatsAppAPIError(response.status_code, body)

        return response.json()

    async def send_message(
        self,
        to: str,
        message_type: MessageType,
        **kwargs: Any,
    ) -> SendMessageResponse:
        """Send a message to a WhatsApp user.

        Args:
            to: Recipient phone number (including country code, no +).
            message_type: Type of message to send.
            **kwargs: Content fields matching the message type (text=TextObject,
                     image=MediaObject, etc.).

        Returns:
            SendMessageResponse with message IDs and contact info.

        Raises:
            WhatsAppAPIError: On API failure.
        """
        content_map: Dict[str, Any] = {
            "text": kwargs.get("text"),
            "image": kwargs.get("image"),
            "audio": kwargs.get("audio"),
            "video": kwargs.get("video"),
            "document": kwargs.get("document"),
            "sticker": kwargs.get("sticker"),
            "location": kwargs.get("location"),
            "contacts": kwargs.get("contacts"),
            "interactive": kwargs.get("interactive"),
            "template": kwargs.get("template"),
        }

        request = SendMessageRequest(
            to=to,
            type=message_type,
            **{k: v for k, v in content_map.items() if v is not None},
        )

        payload = request.model_dump(exclude_none=True)
        result = await self._request("POST", self._build_message_url(), data=payload)
        return SendMessageResponse(**result)

    async def send_text(
        self,
        to: str,
        body: str,
        preview_url: bool = False,
        context: Optional[Dict[str, str]] = None,
    ) -> SendMessageResponse:
        """Send a simple text message."""
        text = TextObject(body=body, preview_url=preview_url)
        return await self.send_message(to, MessageType.TEXT, text=text)

    async def send_image(
        self,
        to: str,
        media_id: Optional[str] = None,
        link: Optional[str] = None,
        caption: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send an image message."""
        image = MediaObject(id=media_id, link=link, caption=caption)
        return await self.send_message(to, MessageType.IMAGE, image=image)

    async def send_audio(
        self,
        to: str,
        media_id: Optional[str] = None,
        link: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send an audio message."""
        audio = MediaObject(id=media_id, link=link)
        return await self.send_message(to, MessageType.AUDIO, audio=audio)

    async def send_video(
        self,
        to: str,
        media_id: Optional[str] = None,
        link: Optional[str] = None,
        caption: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send a video message."""
        video = MediaObject(id=media_id, link=link, caption=caption)
        return await self.send_message(to, MessageType.VIDEO, video=video)

    async def send_document(
        self,
        to: str,
        media_id: Optional[str] = None,
        link: Optional[str] = None,
        caption: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send a document message."""
        document = MediaObject(id=media_id, link=link, caption=caption, filename=filename)
        return await self.send_message(to, MessageType.DOCUMENT, document=document)

    async def send_location(
        self,
        to: str,
        latitude: float,
        longitude: float,
        name: Optional[str] = None,
        address: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send a location message."""
        location = LocationObject(latitude=latitude, longitude=longitude, name=name, address=address)
        return await self.send_message(to, MessageType.LOCATION, location=location)

    async def send_interactive_buttons(
        self,
        to: str,
        body_text: str,
        buttons: List[Dict[str, str]],
        header_text: Optional[str] = None,
        footer_text: Optional[str] = None,
    ) -> SendMessageResponse:
        """Send an interactive button message.

        Args:
            to: Recipient phone number.
            body_text: Main body text (max 1024 chars).
            buttons: List of dicts with 'title' and 'id' keys (max 3 buttons).
            header_text: Optional header text (max 60 chars).
            footer_text: Optional footer text (max 60 chars).
        """
        interactive = InteractiveObject(
            type="button",
            header=InteractiveHeader(type="text", text=header_text) if header_text else None,
            body=InteractiveBody(text=body_text),
            footer=InteractiveFooter(text=footer_text) if footer_text else None,
            action=InteractiveAction(
                buttons=[
                    InteractiveButton(type="reply", title=b["title"], id=b["id"])
                    for b in buttons[:3]
                ]
            ),
        )
        return await self.send_message(to, MessageType.INTERACTIVE, interactive=interactive)

    async def send_template(
        self,
        to: str,
        template_name: str,
        language: str = "en",
        components: Optional[List[Dict[str, Any]]] = None,
    ) -> SendMessageResponse:
        """Send a pre-approved message template."""
        template = MessageTemplate(
            name=template_name,
            language=LanguageCode(language),
            components=[TemplateComponent(**c) for c in components] if components else None,
        )
        return await self.send_message(to, MessageType.TEMPLATE, template=template)

    async def mark_as_read(self, message_id: str) -> Dict[str, Any]:
        """Mark a message as read.

        Args:
            message_id: The ID of the message to mark as read.
        """
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        }
        return await self._request("PUT", self._build_message_url(), data=payload)

    async def get_business_profile(self) -> Dict[str, Any]:
        """Retrieve the WhatsApp Business profile."""
        path = f"/{self.phone_number_id}/whatsapp_business_profile"
        params = {
            "fields": "about,description,email,profile_picture_url,websites"
        }
        return await self._request("GET", path, params=params)

    async def get_phone_numbers(self) -> List[Dict[str, Any]]:
        """Get all phone numbers associated with the WABA."""
        waba_id = self.phone_number_id  # simplified; may need WABA ID
        path = f"/{waba_id}/phone_numbers"
        result = await self._request("GET", path)
        return result.get("data", [])

    async def health_check(self) -> bool:
        """Verify API connectivity by fetching phone number info.

        Returns:
            True if API responds successfully.
        """
        try:
            await self._request("GET", f"/{self.phone_number_id}")
            return True
        except WhatsAppAPIError:
            return False
