from typing import Protocol


class SessionSigner(Protocol):
    """Signs raw session ids into cookie tokens and back, rejecting tampering."""

    def sign(self, session_id: str) -> str: ...

    def unsign(self, token: str) -> str | None: ...
