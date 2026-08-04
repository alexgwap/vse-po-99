from itsdangerous import BadSignature, URLSafeSerializer

from fastapi_email_password.config.session import SessionConfig


class ItsDangerousSessionSigner:
    def __init__(self, config: SessionConfig):
        self._config = config
        self._s = URLSafeSerializer(
            self._config.secret_key.get_secret_value(),
            salt=self._config.signer_salt,
        )

    def sign(self, session_id: str) -> str:
        return self._s.dumps(session_id)

    def unsign(self, token: str) -> str | None:
        try:
            return self._s.loads(token)
        except BadSignature:
            return None
