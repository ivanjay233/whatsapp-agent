"""Media upload and download for WhatsApp Business API."""

from __future__ import annotations

import logging
import mimetypes
from pathlib import Path
from typing import Any, Dict, Optional

from .client import WhatsAppClient

logger = logging.getLogger(__name__)


class MediaManager:
    """Manage media files for WhatsApp messaging.

    Handles uploading, downloading, and retrieving media metadata.

    Args:
        client: An authenticated WhatsAppClient instance.
    """

    SUPPORTED_TYPES = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "audio/ogg": ".ogg",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
        "audio/amr": ".amr",
        "video/mp4": ".mp4",
        "video/3gpp": ".3gp",
        "application/pdf": ".pdf",
    }

    MAX_FILE_SIZES = {
        "image": 5 * 1024 * 1024,        # 5 MB
        "audio": 16 * 1024 * 1024,       # 16 MB
        "video": 16 * 1024 * 1024,       # 16 MB
        "document": 100 * 1024 * 1024,   # 100 MB
        "sticker": 100 * 1024,           # 100 KB
    }

    def __init__(self, client: WhatsAppClient) -> None:
        self._client = client

    def _get_media_type(self, file_path: Path) -> str:
        """Determine media type category from file extension."""
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if not mime_type:
            raise ValueError(f"Cannot determine MIME type for: {file_path}")

        if mime_type not in self.SUPPORTED_TYPES:
            raise ValueError(f"Unsupported media type: {mime_type}. Supported: {list(self.SUPPORTED_TYPES.keys())}")

        # Map MIME to media category
        major = mime_type.split("/")[0]
        if major == "application":
            return "document"
        return major

    def _validate_file(self, file_path: Path) -> str:
        """Validate file exists, is within size limits, and has supported type."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = file_path.stat().st_size
        media_type = self._get_media_type(file_path)

        max_size = self.MAX_FILE_SIZES.get(media_type, float("inf"))
        if file_size > max_size:
            raise ValueError(
                f"File size {file_size} bytes exceeds {max_size} byte limit for {media_type}"
            )

        return media_type

    async def upload_media(
        self,
        file_path: str,
        messaging_product: str = "whatsapp",
    ) -> Dict[str, Any]:
        """Upload media to WhatsApp servers.

        Args:
            file_path: Path to the media file.
            messaging_product: Product identifier (default: 'whatsapp').

        Returns:
            API response with media ID.

        Raises:
            FileNotFoundError: If file doesn't exist.
            ValueError: If file type/size is unsupported.
        """
        path = Path(file_path)
        media_type = self._validate_file(path)

        mime_type, _ = mimetypes.guess_type(str(path))
        if not mime_type:
            mime_type = "application/octet-stream"

        with open(path, "rb") as f:
            files = {
                "file": (path.name, f, mime_type),
                "type": (None, mime_type),
                "messaging_product": (None, messaging_product),
            }
            result = await self._client._request(
                "POST",
                self._client._build_upload_url(),
                files=files,
            )

        logger.info("Uploaded %s as %s (ID: %s)", path.name, media_type, result.get("id"))
        return result

    async def get_media_url(self, media_id: str) -> str:
        """Get the download URL for a media ID.

        Args:
            media_id: Media ID from upload or received message.

        Returns:
            Download URL for the media.
        """
        result = await self._client._request(
            "GET",
            self._client._build_media_url(media_id),
        )
        return result.get("url", "")

    async def download_media(
        self,
        media_id: str,
        output_path: Optional[str] = None,
    ) -> bytes:
        """Download media from WhatsApp servers.

        Args:
            media_id: Media ID to download.
            output_path: Optional local path to save the file.

        Returns:
            Raw media bytes.

        Raises:
            WhatsAppAPIError: If download fails.
        """
        url = await self.get_media_url(media_id)
        if not url:
            raise ValueError(f"No download URL found for media ID: {media_id}")

        headers = {"Authorization": f"Bearer {self._client.access_token}"}
        import httpx

        async with httpx.AsyncClient() as http:
            response = await http.get(url, headers=headers)
            response.raise_for_status()
            data = response.content

        if output_path:
            output = Path(output_path)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
            logger.info("Downloaded media %s to %s (%d bytes)", media_id, output_path, len(data))

        return data

    async def delete_media(self, media_id: str) -> Dict[str, Any]:
        """Delete uploaded media from WhatsApp servers.

        Args:
            media_id: Media ID to delete.

        Returns:
            API response confirming deletion.
        """
        return await self._client._request(
            "DELETE",
            self._client._build_media_url(media_id),
        )

    def get_supported_formats(self) -> Dict[str, str]:
        """Get mapping of supported MIME types to extensions."""
        return dict(self.SUPPORTED_TYPES)
