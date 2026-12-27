from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError

if TYPE_CHECKING:
    from vse_po_99.config.password import PasswordConfig


class Argon2PasswordHasher:
    def __init__(self, config: PasswordConfig) -> None:
        self._config = config
        self._hasher = PasswordHasher(
            time_cost=self._config.argon2_time_cost,
            memory_cost=self._config.argon2_memory_cost,
            parallelism=1,
        )

    def _peppered(self, password: str) -> str:
        return password + self._config.pepper.get_secret_value()

    async def hash(self, password: str) -> str:
        return await asyncio.to_thread(self._hasher.hash, self._peppered(password))

    async def verify(self, password: str, hash: str) -> bool:
        def _verify(h: str, p: str) -> bool:
            try:
                return self._hasher.verify(h, self._peppered(p))
            except VerifyMismatchError:
                return False
            except VerificationError:
                return False

        is_valid = await asyncio.to_thread(_verify, hash, password)
        return is_valid
