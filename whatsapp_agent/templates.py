"""Message template management for WhatsApp Business API."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .client import WhatsAppClient
from .models import TemplateCreateRequest

logger = logging.getLogger(__name__)


class TemplateManager:
    """Manage WhatsApp message templates.

    Args:
        client: An authenticated WhatsAppClient instance.
    """

    def __init__(self, client: WhatsAppClient) -> None:
        self._client = client

    async def list_templates(
        self,
        limit: int = 20,
        offset: int = 0,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve all message templates.

        Args:
            limit: Max templates to return (max 255).
            offset: Pagination offset.
            status: Filter by status ('APPROVED', 'PENDING', 'REJECTED', etc.).

        Returns:
            API response containing template list.
        """
        params: Dict[str, Any] = {
            "limit": min(limit, 255),
            "offset": offset,
        }
        if status:
            params["status"] = status

        return await self._client._request(
            "GET",
            self._client._build_template_url(),
            params=params,
        )

    async def create_template(
        self,
        name: str,
        category: str,
        components: List[Dict[str, Any]],
        language: str = "en",
        allow_category_change: bool = True,
    ) -> Dict[str, Any]:
        """Create a new message template.

        Args:
            name: Template name (alphanumeric and underscores only).
            category: Template category (UTILITY, MARKETING, AUTHENTICATION).
            components: Template components (header, body, footer, buttons).
            language: Template language code (default: 'en').
            allow_category_change: Allow Facebook to re-categorize.

        Returns:
            API response with created template info.
        """
        request = TemplateCreateRequest(
            name=name,
            language=language,
            category=category,
            components=components,
            allow_category_change=allow_category_change,
        )
        return await self._client._request(
            "POST",
            self._client._build_template_url(),
            data=request.model_dump(exclude_none=True),
        )

    async def get_template(self, template_id: str) -> Dict[str, Any]:
        """Get a specific template by ID.

        Args:
            template_id: The template ID.

        Returns:
            Template details.
        """
        path = f"/{template_id}"
        return await self._client._request("GET", path)

    async def update_template(
        self,
        template_id: str,
        components: Optional[List[Dict[str, Any]]] = None,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update an existing template.

        Args:
            template_id: The template ID to update.
            components: Updated components (optional).
            category: Updated category (optional).

        Returns:
            API response.
        """
        payload: Dict[str, Any] = {}
        if components is not None:
            payload["components"] = components
        if category is not None:
            payload["category"] = category

        path = f"/{template_id}"
        return await self._client._request("POST", path, data=payload)

    async def delete_template(self, template_id: str) -> Dict[str, Any]:
        """Delete a message template.

        Args:
            template_id: The template ID or name to delete.

        Returns:
            API response confirming deletion.
        """
        path = f"/{template_id}"
        return await self._client._request("DELETE", path)

    async def delete_template_by_name(self, name: str) -> Dict[str, Any]:
        """Delete a template by name.

        Args:
            name: The template name.

        Returns:
            API response confirming deletion.
        """
        return await self.delete_template(name)

    async def get_template_namespace(self, waba_id: str) -> str:
        """Get the template namespace for a WABA.

        Args:
            waba_id: WhatsApp Business Account ID.

        Returns:
            Namespace string.
        """
        path = f"/{waba_id}/message_templates"
        fields = {"fields": "id,name,namespace"}
        result = await self._client._request("GET", path, params=fields)
        data = result.get("data", [])
        if data:
            return data[0].get("namespace", "")
        return ""
