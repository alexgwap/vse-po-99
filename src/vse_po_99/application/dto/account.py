from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vse_po_99.domain.access import Role
    from vse_po_99.domain.user import User


@dataclass(frozen=True, slots=True, kw_only=True)
class ChangeAccessDto:
    id: str
    role: Role
    blocked: bool
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class AccountProfileUpdateDto:
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    email: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class ContactDto:
    phone: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ChangeEmailDto:
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class VerifyEmailDto:
    code: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PreferencesDto:
    workspace: str
    notifications: list[str]
    sound: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class AccessDto:
    role: Role
    blocked: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class AccountDto(AccessDto):
    id: str
    first_name: str
    last_name: str
    email: str
    is_verified: bool
    phone: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ContactInfoDto:
    email: str
    phone: str | None
    role: Role

    @classmethod
    def from_domain(cls, user: User) -> ContactInfoDto:
        return cls(email=user.email, phone=user.phone, role=user.role)
