from dataclasses import dataclass, field, replace
from datetime import datetime  # noqa: TC003 - Polyfactory reads this annotation

from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleCode, require


@dataclass(frozen=True, slots=True, kw_only=True)
class User:
    id: str
    email: str
    first_name: str
    last_name: str
    is_verified: bool
    password_hash: str = field(repr=False)
    phone: str | None = None
    role: Role = Role.CUSTOMER
    blocked: bool = False
    access_version: int = 0
    retained_session_id: str | None = field(default=None, repr=False)
    created_at: datetime | None = field(default=None, compare=False)
    updated_at: datetime | None = field(default=None, compare=False)
    deleted_at: datetime | None = None

    def accepts_session(self, session_id: str, access_version: int) -> bool:
        return self.is_active and (
            self.access_version == access_version
            or self.retained_session_id == session_id
        )

    @property
    def login_credential(self) -> str:
        # Keep challenges issued before the migration usable at version zero.
        if self.access_version == 0:
            return self.password_hash
        return f"{self.access_version}:{self.password_hash}"

    @property
    def is_active(self) -> bool:
        return self.deleted_at is None and self.is_verified and not self.blocked

    @property
    def is_active_admin(self) -> bool:
        return self.is_active and self.role == Role.ADMIN

    def change_access(
        self, *, role: Role, blocked: bool, another_active_admin: bool
    ) -> User:
        require(self.deleted_at is None, RuleCode.NOT_FOUND)
        updated = replace(self, role=role, blocked=blocked)
        require(
            not self.is_active_admin or updated.is_active_admin or another_active_admin,
            RuleCode.LAST_ADMIN,
        )
        return updated

    def delete_account(self, at: datetime, *, another_active_admin: bool) -> User:
        if self.deleted_at is not None:
            return self
        require(self.is_active, RuleCode.INACTIVE_SESSION)
        blocked = self.change_access(
            role=self.role, blocked=True, another_active_admin=another_active_admin
        )
        return replace(
            blocked,
            email=f"{self.id}@deleted.invalid",
            first_name="",
            last_name="",
            phone=None,
            password_hash="",
            is_verified=False,
            access_version=self.access_version + 1,
            retained_session_id=None,
            deleted_at=at,
        )

    def require_staff(self) -> str:
        require(self.is_active, RuleCode.INACTIVE_SESSION)
        require(self.role.works, RuleCode.STAFF_REQUIRED)
        return self.id

    def require_admin(self) -> str:
        require(self.is_active, RuleCode.INACTIVE_SESSION)
        require(self.role == Role.ADMIN, RuleCode.ADMIN_REQUIRED)
        return self.id
