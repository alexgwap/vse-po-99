import string
from collections.abc import Iterable, Iterator

from fastapi_email_password.config.password import PasswordConfig

_SPECIAL_CHARS = frozenset(string.punctuation)

_MIN_CONTEXT_TOKEN_LENGTH = 3

_COMMON_PASSWORDS = frozenset(
    {
        "123456",
        "123456789",
        "12345678",
        "12345",
        "1234567",
        "1234567890",
        "qwerty",
        "qwerty123",
        "password",
        "password1",
        "password123",
        "passw0rd",
        "admin",
        "welcome",
        "welcome1",
        "letmein",
        "iloveyou",
        "abc123",
        "111111",
        "000000",
        "monkey",
        "dragon",
        "sunshine",
        "princess",
        "football",
        "baseball",
        "superman",
        "trustno1",
        "changeme",
    }
)


class PasswordPolicyError(ValueError):
    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        super().__init__("Password " + "; ".join(violations))


class SimplePasswordValidator:
    def __init__(self, config: PasswordConfig) -> None:
        self._config = config

    def validate(self, password: str, *, context: Iterable[str] = ()) -> None:
        violations = list(self._violations(password, context))
        if violations:
            raise PasswordPolicyError(violations)

    def _violations(self, password: str, context: Iterable[str]) -> Iterator[str]:
        cfg = self._config
        length = len(password)

        if length < cfg.min_length:
            yield f"must be at least {cfg.min_length} characters long"
        if length > cfg.max_length:
            yield f"must be at most {cfg.max_length} characters long"

        if cfg.require_letter and not any(c.isalpha() for c in password):
            yield "must contain a letter"
        if cfg.require_upper and not any(c.isupper() for c in password):
            yield "must contain an uppercase letter"
        if cfg.require_lower and not any(c.islower() for c in password):
            yield "must contain a lowercase letter"
        if cfg.require_digit and not any(c.isdigit() for c in password):
            yield "must contain a digit"
        if cfg.require_special and not any(c in _SPECIAL_CHARS for c in password):
            yield "must contain a special character"

        if cfg.block_common and password.casefold() in _COMMON_PASSWORDS:
            yield "is too common"

        if cfg.block_context and self._matches_context(password, context):
            yield "must not contain your personal information"

    @staticmethod
    def _matches_context(password: str, context: Iterable[str]) -> bool:
        folded = password.casefold()
        for raw in context:
            for token in _context_tokens(raw):
                if len(token) >= _MIN_CONTEXT_TOKEN_LENGTH and token in folded:
                    return True
        return False


def _context_tokens(value: str) -> Iterator[str]:
    folded = value.casefold().strip()
    if not folded:
        return
    yield folded
    local, _, domain = folded.partition("@")
    if local and local != folded:
        yield local
    if domain:
        yield domain.partition(".")[0]
