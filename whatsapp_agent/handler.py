"""Webhook handler and message router for WhatsApp Business API events."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Any, Awaitable, Callable, Dict, List, Optional

from .models import WebhookPayload

logger = logging.getLogger(__name__)

MessageHandler = Callable[..., Awaitable[Any]]
StatusHandler = Callable[..., Awaitable[Any]]


class WebhookVerificationError(Exception):
    """Raised when webhook signature verification fails."""


class WebhookHandler:
    """Process and route incoming WhatsApp webhook events.

    Verifies webhook signatures, parses payloads, and dispatches
    messages/statuses to registered handlers.

    Args:
        app_secret: WhatsApp app secret for signature verification (optional).
    """

    def __init__(self, app_secret: Optional[str] = None) -> None:
        self.app_secret = app_secret
        self._message_handlers: Dict[str, List[MessageHandler]] = {}
        self._status_handlers: Dict[str, List[StatusHandler]] = {}
        self._fallback_handler: Optional[MessageHandler] = None

    def _verify_signature(self, body: str, signature: str) -> bool:
        """Verify the X-Hub-Signature-256 header.

        Args:
            body: Raw request body as string.
            signature: The signature from X-Hub-Signature-256 header.

        Returns:
            True if signature is valid.
        """
        if not self.app_secret:
            logger.warning("No app_secret configured; skipping signature verification")
            return True

        expected = hmac.new(
            self.app_secret.encode("utf-8"),
            body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Support both "sha256=..." and bare hex formats
        provided = signature.replace("sha256=", "").strip()
        return hmac.compare_digest(expected, provided)

    def verify_webhook(self, body: str, signature_header: str) -> bool:
        """Verify incoming webhook signature.

        Call this in your webhook endpoint before processing the payload.

        Args:
            body: Raw request body string.
            signature_header: Value of X-Hub-Signature-256 header.

        Returns:
            True if signature is valid.
        """
        return self._verify_signature(body, signature_header)

    def handle_verification_request(
        self,
        mode: Optional[str],
        token: Optional[str],
        challenge: Optional[str],
        verify_token: str,
    ) -> Optional[str]:
        """Handle WhatsApp webhook verification (GET) requests.

        Args:
            mode: hub.mode query parameter.
            token: hub.verify_token query parameter.
            challenge: hub.challenge query parameter.
            verify_token: Your configured verify token.

        Returns:
            Challenge string to echo back, or None if verification fails.
        """
        if mode == "subscribe" and token == verify_token and challenge is not None:
            logger.info("Webhook verification successful")
            return challenge

        logger.warning(
            "Webhook verification failed: mode=%s, token_match=%s",
            mode,
            token == verify_token,
        )
        return None

    def on_message(self, message_type: str = "*") -> Callable:
        """Decorator to register a handler for specific message types.

        Args:
            message_type: Message type to handle ('text', 'image', '*', etc.).

        Usage:
            @handler.on_message('text')
            async def handle_text(message, phone_number_id):
                ...
        """

        def decorator(func: MessageHandler) -> MessageHandler:
            if message_type not in self._message_handlers:
                self._message_handlers[message_type] = []
            self._message_handlers[message_type].append(func)
            return func

        return decorator

    def on_status(self, status_type: str = "*") -> Callable:
        """Decorator to register a handler for status updates.

        Args:
            status_type: Status type ('sent', 'delivered', 'read', 'failed', '*').
        """

        def decorator(func: StatusHandler) -> StatusHandler:
            if status_type not in self._status_handlers:
                self._status_handlers[status_type] = []
            self._status_handlers[status_type].append(func)
            return func

        return decorator

    def fallback(self, func: MessageHandler) -> MessageHandler:
        """Register a fallback handler for unmatched messages."""
        self._fallback_handler = func
        return func

    async def process_payload(self, raw_body: str) -> List[Any]:
        """Parse and dispatch a webhook payload to registered handlers.

        Args:
            raw_body: Raw JSON body of the webhook request.

        Returns:
            List of results from each handler invocation.
        """
        data = json.loads(raw_body)
        payload = WebhookPayload(**data)
        results: List[Any] = []

        for entry in payload.entry:
            for change in entry.changes:
                value = change.value

                # Process messages
                if value.messages:
                    for msg in value.messages:
                        results.extend(
                            await self._dispatch_message(msg, value)
                        )

                # Process statuses
                if value.statuses:
                    for status in value.statuses:
                        results.extend(
                            await self._dispatch_status(status, value)
                        )

        return results

    async def _dispatch_message(
        self,
        message: Dict[str, Any],
        value: Any,
    ) -> List[Any]:
        """Dispatch a single message to matching handlers."""
        msg_type = message.get("type", "unknown")
        handlers = self._message_handlers.get(msg_type, [])
        wildcard = self._message_handlers.get("*", [])
        results: List[Any] = []

        all_handlers = handlers + wildcard

        if not all_handlers and self._fallback_handler:
            all_handlers = [self._fallback_handler]

        for handler in all_handlers:
            try:
                result = await handler(
                    message=message,
                    phone_number_id=value.metadata.get("phone_number_id") if value.metadata else None,
                    contacts=value.contacts,
                )
                results.append(result)
            except Exception as e:
                logger.exception("Handler error for %s message: %s", msg_type, e)
                results.append(e)

        return results

    async def _dispatch_status(
        self,
        status: Dict[str, Any],
        value: Any,
    ) -> List[Any]:
        """Dispatch a status update to matching handlers."""
        status_type = status.get("status", "unknown")
        handlers = self._status_handlers.get(status_type, [])
        wildcard = self._status_handlers.get("*", [])
        results: List[Any] = []

        all_handlers = handlers + wildcard

        for handler in all_handlers:
            try:
                result = await handler(
                    status=status,
                    phone_number_id=value.metadata.get("phone_number_id") if value.metadata else None,
                )
                results.append(result)
            except Exception as e:
                logger.exception("Status handler error: %s", e)
                results.append(e)

        return results

    def get_routes_summary(self) -> Dict[str, List[str]]:
        """Get a summary of all registered handlers."""
        return {
            "message_handlers": {
                k: [f.__name__ for f in v]
                for k, v in self._message_handlers.items()
            },
            "status_handlers": {
                k: [f.__name__ for f in v]
                for k, v in self._status_handlers.items()
            },
            "fallback": self._fallback_handler.__name__ if self._fallback_handler else None,
        }
