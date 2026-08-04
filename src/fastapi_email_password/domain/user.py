from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class User:
    id: str
    email: str
    first_name: str
    last_name: str
    is_verified: bool
    password_hash: str
    photo_key: str | None = None
