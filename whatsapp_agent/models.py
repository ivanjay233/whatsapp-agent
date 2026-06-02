"""Pydantic models for WhatsApp Business API data structures."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class MessageType(str, Enum):
    """Supported WhatsApp message types."""

    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    DOCUMENT = "document"
    STICKER = "sticker"
    INTERACTIVE = "interactive"
    TEMPLATE = "template"
    LOCATION = "location"
    CONTACTS = "contacts"
    REACTION = "reaction"


class LanguageCode(str, Enum):
    """Supported template language codes."""

    EN = "en"
    EN_US = "en_US"
    EN_GB = "en_GB"
    ES = "es"
    FR = "fr"
    PT_BR = "pt_BR"
    HI = "hi"
    AR = "ar"
    ZH_CN = "zh_CN"
    JA = "ja"
    KO = "ko"
    DE = "de"
    IT = "it"
    RU = "ru"


class TextObject(BaseModel):
    """Text message content."""

    body: str = Field(..., description="Message text", max_length=4096)
    preview_url: bool = Field(default=False, description="Show URL preview")


class MediaObject(BaseModel):
    """Media attachment (image, audio, video, document)."""

    id: Optional[str] = Field(default=None, description="Media ID from upload")
    link: Optional[str] = Field(default=None, description="Public URL of media")
    caption: Optional[str] = Field(default=None, description="Media caption")
    filename: Optional[str] = Field(default=None, description="Document filename")

    @field_validator("id")
    @classmethod
    def check_id_or_link(cls, v: Optional[str], info: Any) -> Optional[str]:
        """Ensure either id or link is provided."""
        values = info.data
        if not v and not values.get("link"):
            raise ValueError("Either 'id' or 'link' must be provided")
        return v


class LocationObject(BaseModel):
    """Location message content."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    name: Optional[str] = Field(default=None)
    address: Optional[str] = Field(default=None)


class ContactName(BaseModel):
    """Contact name component."""

    formatted_name: str = Field(..., description="Full name")
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class ContactPhone(BaseModel):
    """Contact phone number."""

    phone: str = Field(..., description="Phone number")
    wa_id: Optional[str] = None
    type: str = Field(default="CELL")


class ContactObject(BaseModel):
    """Contact message content."""

    addresses: Optional[List[Dict[str, str]]] = None
    name: ContactName
    phones: List[ContactPhone]


class ButtonParameter(BaseModel):
    """Parameter for interactive button reply."""

    type: str = Field(default="payload", description="Parameter type")
    payload: Optional[str] = Field(default=None, max_length=256)
    text: Optional[str] = Field(default=None, max_length=128)


class InteractiveButton(BaseModel):
    """Interactive button definition."""

    type: str = Field(default="reply")
    title: str = Field(..., max_length=20)
    id: str = Field(..., max_length=256)


class InteractiveAction(BaseModel):
    """Interactive message action buttons."""

    buttons: List[InteractiveButton] = Field(..., max_length=3)


class InteractiveBody(BaseModel):
    """Interactive message body text."""

    text: str = Field(..., max_length=1024)


class InteractiveFooter(BaseModel):
    """Interactive message footer text."""

    text: str = Field(..., max_length=60)


class InteractiveHeader(BaseModel):
    """Interactive message header."""

    type: str = Field(default="text")
    text: Optional[str] = Field(default=None, max_length=60)


class InteractiveObject(BaseModel):
    """Interactive message (list/reply buttons)."""

    type: str = Field(default="button")
    header: Optional[InteractiveHeader] = None
    body: InteractiveBody
    footer: Optional[InteractiveFooter] = None
    action: InteractiveAction


class TemplateComponentParameter(BaseModel):
    """Parameter for template component."""

    type: str = Field(..., description="Parameter type (text, currency, date_time, image, etc.)")
    text: Optional[str] = Field(default=None)
    payload: Optional[str] = Field(default=None)
    image: Optional[MediaObject] = None
    video: Optional[MediaObject] = None
    document: Optional[MediaObject] = None
    currency: Optional[Dict[str, Any]] = None
    date_time: Optional[Dict[str, Any]] = None


class TemplateComponent(BaseModel):
    """Component within a message template."""

    type: str = Field(..., description="Component type (header, body, footer, button)")
    parameters: List[TemplateComponentParameter] = Field(default_factory=list)


class MessageTemplate(BaseModel):
    """WhatsApp message template reference."""

    name: str = Field(..., description="Template name")
    language: LanguageCode = Field(default=LanguageCode.EN, description="Template language")
    components: Optional[List[TemplateComponent]] = Field(default=None)
    namespace: Optional[str] = Field(default=None)


class SendMessageRequest(BaseModel):
    """Request payload for sending a WhatsApp message."""

    messaging_product: str = Field(default="whatsapp")
    recipient_type: str = Field(default="individual")
    to: str = Field(..., description="Recipient phone number")
    type: Optional[MessageType] = None
    text: Optional[TextObject] = None
    image: Optional[MediaObject] = None
    audio: Optional[MediaObject] = None
    video: Optional[MediaObject] = None
    document: Optional[MediaObject] = None
    sticker: Optional[MediaObject] = None
    location: Optional[LocationObject] = None
    contacts: Optional[List[ContactObject]] = None
    interactive: Optional[InteractiveObject] = None
    template: Optional[MessageTemplate] = None
    context: Optional[Dict[str, str]] = Field(default=None, description="Reply context")

    @field_validator("type")
    @classmethod
    def type_must_match_content(cls, v: Optional[MessageType], info: Any) -> Optional[MessageType]:
        """Validate that content matches declared type."""
        if v is None:
            return v
        type_to_field = {
            MessageType.TEXT: "text",
            MessageType.IMAGE: "image",
            MessageType.AUDIO: "audio",
            MessageType.VIDEO: "video",
            MessageType.DOCUMENT: "document",
            MessageType.LOCATION: "location",
            MessageType.CONTACTS: "contacts",
            MessageType.INTERACTIVE: "interactive",
            MessageType.TEMPLATE: "template",
        }
        expected_field = type_to_field.get(v)
        if expected_field and info.data.get(expected_field) is None:
            raise ValueError(f"Field '{expected_field}' is required when type='{v.value}'")
        return v


class SendMessageResponse(BaseModel):
    """Response from WhatsApp send message API."""

    messaging_product: str = "whatsapp"
    contacts: List[Dict[str, Any]] = Field(default_factory=list)
    messages: List[Dict[str, Any]] = Field(default_factory=list)


class WebhookEntryChangeValue(BaseModel):
    """Value inside a webhook change."""

    messaging_product: str = "whatsapp"
    metadata: Optional[Dict[str, Any]] = None
    contacts: Optional[List[Dict[str, Any]]] = None
    messages: Optional[List[Dict[str, Any]]] = None
    statuses: Optional[List[Dict[str, Any]]] = None
    errors: Optional[List[Dict[str, Any]]] = None


class WebhookEntryChange(BaseModel):
    """Change inside a webhook entry."""

    field: str = ""
    value: WebhookEntryChangeValue


class WebhookEntry(BaseModel):
    """Entry in a webhook payload."""

    id: str = ""
    changes: List[WebhookEntryChange] = Field(default_factory=list)


class WebhookPayload(BaseModel):
    """Incoming webhook payload from WhatsApp."""

    object: str = ""
    entry: List[WebhookEntry] = Field(default_factory=list)


class TemplateCreateRequest(BaseModel):
    """Request to create a new message template."""

    name: str = Field(..., pattern=r"^[a-zA-Z0-9_]+$", max_length=512)
    language: str = Field(default="en")
    category: str = Field(default="UTILITY")
    components: List[Dict[str, Any]]
    allow_category_change: bool = Field(default=True)


class BusinessProfile(BaseModel):
    """WhatsApp Business profile information."""

    about: Optional[str] = None
    description: Optional[str] = None
    email: Optional[str] = None
    profile_picture_url: Optional[str] = None
    websites: Optional[List[str]] = None


class PhoneNumberInfo(BaseModel):
    """Registered WhatsApp phone number info."""

    display_phone_number: str = ""
    display_name: str = ""
    id: str = ""
    verified_name: Optional[str] = None
    quality_rating: Optional[str] = None
    code_verification_status: Optional[str] = None
