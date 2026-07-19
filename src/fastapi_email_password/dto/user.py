from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class UserCreateDto:
    email: str
    password_hash: str


@dataclass(frozen=True, slots=True, kw_only=True)
class UserUpdateDto:
    id: str
    email: str | None
    is_verified: bool | None
    password_hash: str | None
