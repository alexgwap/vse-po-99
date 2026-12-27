from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class UserCreateDto:
    email: str
    first_name: str
    last_name: str
    password_hash: str
    phone: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class UserUpdateDto:
    phone: str | None = None
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    is_verified: bool | None = None
    password_hash: str | None = None
    retain_session_id: str | None = None
