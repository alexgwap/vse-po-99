from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    from vse_po_99.config.resend import ResendConfig


def build_email_http_client(config: ResendConfig) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=config.base_url,
        timeout=httpx.Timeout(config.timeout_seconds),
        headers={
            "Authorization": f"Bearer {config.api_key.get_secret_value()}",
            "User-Agent": config.user_agent,
        },
        http2=True,
        transport=httpx.AsyncHTTPTransport(retries=3),
    )
