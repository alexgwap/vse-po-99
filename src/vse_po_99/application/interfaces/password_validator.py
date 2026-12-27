from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Iterable


class PasswordValidator(Protocol):
    """Enforces the password policy, raising on the first failing set of rules."""

    def validate(self, password: str, *, context: Iterable[str] = ()) -> None: ...
