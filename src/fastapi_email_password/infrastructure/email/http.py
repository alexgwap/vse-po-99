from typing import NewType

import httpx

from fastapi_email_password.config.resend import ResendConfig

EmailHTTPClient = NewType("EmailHTTPClient", httpx.AsyncClient)
"""Dedicated httpx client for the email provider.

A distinct type so the container can hold several httpx clients side by side —
this auth service is meant to be embedded in larger apps that talk to other
upstreams over their own clients, and a bare ``httpx.AsyncClient`` binding would
collide with theirs.
"""


def build_email_http_client(config: ResendConfig) -> EmailHTTPClient:
    return EmailHTTPClient(
        httpx.AsyncClient(
            base_url=config.base_url,
            timeout=httpx.Timeout(config.timeout_seconds),
            headers={
                "Authorization": f"Bearer {config.api_key.get_secret_value()}",
                "User-Agent": config.user_agent,
            },
            http2=True,
            transport=httpx.AsyncHTTPTransport(retries=3),
        )
    )
