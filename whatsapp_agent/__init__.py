"""WhatsApp Agent - WhatsApp Business API toolkit for AI agent integration."""

from __future__ import annotations

from .client import WhatsAppClient, WhatsAppAPIError, WhatsAppClientError
from .handler import WebhookHandler
from .media import MediaManager
from .models import (
    BusinessProfile,
    ContactObject,
    InteractiveObject,
    LanguageCode,
    LocationObject,
    MediaObject,
    MessageTemplate,
    MessageType,
    PhoneNumberInfo,
    SendMessageRequest,
    SendMessageResponse,
    TextObject,
    WebhookPayload,
)
from .templates import TemplateManager

__all__ = [
    "WhatsAppClient",
    "WhatsAppAPIError",
    "WhatsAppClientError",
    "WebhookHandler",
    "MediaManager",
    "TemplateManager",
    "BusinessProfile",
    "ContactObject",
    "InteractiveObject",
    "LanguageCode",
    "LocationObject",
    "MediaObject",
    "MessageTemplate",
    "MessageType",
    "PhoneNumberInfo",
    "SendMessageRequest",
    "SendMessageResponse",
    "TextObject",
    "WebhookPayload",
]

__version__ = "0.1.0"
