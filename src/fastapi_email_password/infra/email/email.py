import httpx

from fastapi_email_password.config.resend import ResendConfig


class ResendApiError(Exception):
    pass


class ResendEmail:
    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        config: ResendConfig,
    ) -> None:
        # self._client = client
        self._config = config
        self._client = httpx.AsyncClient(
            base_url="https://api.resend.com",
            http2=True,
            timeout=httpx.Timeout(10.0),
            headers={
                "Authorization": f"Bearer {self._config.api_key}",
                "User-Agent": "FastAPI-EmailPassword/0.1",
            },
        )

        def _sender(self) -> str:
            return f"{self._config.sender_name} <{self._config.sender_email}>"

        async def send(self, text: str, subject: str, to: str) -> str:
            payload = {
                "to": to,
                "from": self._sender,
                "subject": subject,
                "text": text,
            }
            return (await self._request("POST", "/emails", json=payload))["id"]

        async def get_email(self, email_id: str) -> dict:
            return await self._request("GET", f"/emails/{email_id}")

        async def _request(self, method: str, url: str, **kw) -> dict:
            try:
                response = await self._client.request(method, url, **kw)
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                detail = exc.response.text
                raise ResendApiError(f"{exc.response.status_code}: {detail}") from exc
            except httpx.HTTPError as exc:
                raise ResendApiError(str(exc)) from exc
            return response.json()
