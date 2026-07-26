from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class UserCreateDto:
    email: str
    password_hash: str


@dataclass(frozen=True, slots=True, kw_only=True)
class UserUpdateDto:
    email: str | None = None
    is_verified: bool | None = None
    password_hash: str | None = None
