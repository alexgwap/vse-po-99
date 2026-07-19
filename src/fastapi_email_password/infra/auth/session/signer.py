from itsdangerous import BadSignature, SignatureExpired, URLSafeSerializer

from fastapi_email_password.config.auth import AuthConfig


class ItsDangerousSessionSigner:
    def __init__(self, config: AuthConfig):
        self._config = config
        self._s = URLSafeSerializer(
            self._config.secret_key.get_secret_value(),
            salt=self._config.signer_salt,
        )

    def sign(self, session_id: str) -> str:
        return self._s.dumps(session_id)

    def unsign(self, token: str) -> str | None:
        try:
            return self._s.loads(token, max_age=self._config.session_ttl_seconds)
        except SignatureExpired:
            return None
        except BadSignature:
            return None
