from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class UserCreateDto:
    email: str
    first_name: str
    last_name: str
    password_hash: str
    photo_key: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class UserUpdateDto:
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    is_verified: bool | None = None
    photo_key: str | None = None
    password_hash: str | None = None
