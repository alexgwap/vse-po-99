from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.dto.account import (
    AccessDto,
    ContactInfoDto,
    PreferencesDto,
)
from vse_po_99.application.interactors.user import (
    GetUserProfileInteractor,  # noqa: TC001 - Dishka reads this annotation
    UpdateUserProfileInteractor,  # noqa: TC001 - Dishka reads this annotation
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    AccountGateway,
    EmailChangeStore,
    EmailVerificationTokenStore,
    LoginChallengeStore,
    PasswordHasher,
    PasswordResetTokenStore,
    TaskManager,
    TransactionManager,
    UserCacheInvalidator,
)
from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleCode, RuleError, require

if TYPE_CHECKING:
    from vse_po_99.application.dto.account import (
        AccountDto,
        AccountProfileUpdateDto,
        ChangeAccessDto,
        ChangeEmailDto,
        ContactDto,
        VerifyEmailDto,
    )
    from vse_po_99.domain.user import User


class ListAccountsInteractor:
    def __init__(self, gateway: AccountGateway) -> None:
        self._gateway = gateway

    async def __call__(self, offset: int, user: User) -> list[AccountDto]:
        user.require_admin()
        return await self._gateway.directory(offset)


class UpdateAccountProfileInteractor:
    def __init__(
        self,
        gateway: AccountGateway,
        trx: TransactionManager,
        cache: UserCacheInvalidator,
        challenges: LoginChallengeStore,
        reset: PasswordResetTokenStore,
        verification: EmailVerificationTokenStore,
        email_changes: EmailChangeStore,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._cache = cache
        self._challenges = challenges
        self._reset = reset
        self._verification = verification
        self._email_changes = email_changes

    async def __call__(
        self, user_id: str, data: AccountProfileUpdateDto, user: User
    ) -> AccountDto:
        account, email_changed = await self._gateway.update_profile(
            user.require_admin(), user_id, data
        )
        if email_changed:
            await self._reset.invalidate(user_id)
            await self._verification.invalidate(user_id)
            await self._challenges.invalidate(user_id)
            await self._email_changes.invalidate(user_id)
        await self._trx.commit()
        await self._cache.delete(user_id)
        return account


class ChangeAccessInteractor:
    def __init__(
        self,
        gateway: AccountGateway,
        trx: TransactionManager,
        challenges: LoginChallengeStore,
        cache: UserCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._challenges = challenges
        self._cache = cache

    async def __call__(self, dto: ChangeAccessDto, user: User) -> AccessDto:
        author = user.require_admin()
        require(dto.reason.strip(), RuleCode.REASON_REQUIRED)
        await self._gateway.change(author, dto.id, dto.role, dto.blocked, dto.reason)
        await self._challenges.invalidate(dto.id)
        await self._trx.commit()
        await self._cache.delete(dto.id)
        return AccessDto(role=dto.role, blocked=dto.blocked)


class GetContactInteractor:
    def __init__(self, profile: GetUserProfileInteractor) -> None:
        self._profile = profile

    async def __call__(self, user: User) -> ContactInfoDto:
        profile = await self._profile(user.id)
        return ContactInfoDto.from_domain(profile)


class UpdateContactInteractor:
    def __init__(self, update: UpdateUserProfileInteractor) -> None:
        self._update = update

    async def __call__(self, dto: ContactDto, user: User) -> ContactInfoDto:
        profile = await self._update(user.id, phone=dto.phone)
        return ContactInfoDto.from_domain(profile)


class RequestEmailChangeInteractor:
    def __init__(
        self,
        gateway: AccountGateway,
        hasher: PasswordHasher,
        codes: EmailChangeStore,
        tasks: TaskManager,
    ) -> None:
        self._gateway = gateway
        self._hasher = hasher
        self._codes = codes
        self._tasks = tasks

    async def __call__(self, dto: ChangeEmailDto, user: User) -> None:
        user_id = user.id
        credential = await self._gateway.credential(user_id)
        require(
            await self._hasher.verify(dto.password, credential),
            RuleCode.INVALID_PASSWORD,
        )
        code = await self._codes.create(user_id, dto.email, credential)
        await self._tasks.send_2fa(dto.email, code, email_change=True)


class ConfirmEmailChangeInteractor:
    def __init__(
        self,
        gateway: AccountGateway,
        trx: TransactionManager,
        challenges: LoginChallengeStore,
        codes: EmailChangeStore,
        reset: PasswordResetTokenStore,
        cache: UserCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._challenges = challenges
        self._codes = codes
        self._reset = reset
        self._cache = cache

    async def __call__(self, dto: VerifyEmailDto, user: User) -> None:
        user_id = user.id
        credential = await self._gateway.credential(user_id)
        email = await self._codes.claim(user_id, dto.code, credential)
        if not email:
            raise RuleError(RuleCode.INVALID_CODE)
        await self._gateway.email(user_id, email)
        await self._reset.invalidate(user_id)
        await self._challenges.invalidate(user_id)
        await self._trx.commit()
        await self._cache.delete(user_id)


class GetPreferencesInteractor:
    def __init__(self, gateway: AccountGateway) -> None:
        self._gateway = gateway

    async def __call__(self, user: User) -> PreferencesDto:
        value = await self._gateway.preferences(user.require_staff(), None)
        if value:
            return value
        workspace, notice = {
            Role.CHEF: ("kitchen", "confirm"),
            Role.COURIER: ("delivery", "ready"),
        }.get(user.role, ("operator", "created"))
        return PreferencesDto(workspace=workspace, notifications=[notice], sound=False)


class UpdatePreferencesInteractor:
    def __init__(self, gateway: AccountGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, dto: PreferencesDto, user: User) -> PreferencesDto:
        await self._gateway.preferences(user.require_staff(), dto)
        await self._trx.commit()
        return dto
