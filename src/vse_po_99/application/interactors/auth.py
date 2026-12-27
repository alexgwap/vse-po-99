from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from vse_po_99.application.dto.user import UserCreateDto, UserUpdateDto
from vse_po_99.application.errors import (
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    SamePasswordError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    AccountGateway,
    EmailVerificationTokenStore,
    LoginChallengeStore,
    PasswordHasher,
    PasswordResetTokenStore,
    PasswordValidator,
    SessionSigner,
    SessionStore,
    TaskManager,
    TransactionManager,
    UserCacheInvalidator,
    UserReader,
    UserSaver,
    UserUpdater,
    UUIDGenerator,
)
from vse_po_99.application.interfaces.user_gateway import (  # noqa: TC001
    CredentialReader,
)
from vse_po_99.domain.errors import RuleCode, RuleError, require

if TYPE_CHECKING:
    from vse_po_99.application.dto.session import SessionDto
    from vse_po_99.domain.user import User

logger = logging.getLogger(__name__)


class RegisterInteractor:
    def __init__(
        self,
        password_validator: PasswordValidator,
        password_hasher: PasswordHasher,
        user_saver: UserSaver,
        email_token: EmailVerificationTokenStore,
        task_manager: TaskManager,
        uuid_generator: UUIDGenerator,
        trx: TransactionManager,
    ) -> None:
        self._password_validator = password_validator
        self._password_hasher = password_hasher
        self._user_saver = user_saver
        self._email_token = email_token
        self._task_manager = task_manager
        self._uuid_generator = uuid_generator
        self._trx = trx

    async def __call__(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        *,
        phone: str | None = None,
    ) -> None:
        self._password_validator.validate(password, context=[email])
        password_hash = await self._password_hasher.hash(password)
        user = await self._user_saver.create(
            str(self._uuid_generator()),
            UserCreateDto(
                email=email,
                password_hash=password_hash,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
            ),
        )
        if user is None:
            logger.info("Registration rejected: email already in use")
            raise UserAlreadyExistsError()
        # Issue the link before the new account can be edited in another transaction.
        token = await self._email_token.create(user.id)
        await self._trx.commit()
        logger.info("Registered new user %s", user.id)
        await self._task_manager.send_confirmation(email, token)


class CheckVerificationTokenInteractor:
    def __init__(self, email_token: EmailVerificationTokenStore) -> None:
        self._email_token = email_token

    async def __call__(self, token: str) -> str:
        user_id = await self._email_token.peek(token)
        if user_id is None:
            raise InvalidVerificationTokenError()
        return user_id


class VerifyEmailInteractor:
    def __init__(
        self,
        email_token: EmailVerificationTokenStore,
        user_reader: CredentialReader,
        user_updater: UserUpdater,
        trx: TransactionManager,
        cache: UserCacheInvalidator,
    ) -> None:
        self._email_token = email_token
        self._user_reader = user_reader
        self._user_updater = user_updater
        self._trx = trx
        self._cache = cache

    async def __call__(self, token: str) -> None:
        user_id = await self._email_token.peek(token)
        if user_id is None:
            raise InvalidVerificationTokenError()
        # An email edit can revoke the link while this request waits for the row.
        user = await self._user_reader.lock_user(user_id)
        if user is None:
            logger.warning("Email verification for missing user %s", user_id)
            raise UserNotFoundError()
        if await self._email_token.consume(token) != user_id:
            raise InvalidVerificationTokenError()
        await self._user_updater.update(user_id, UserUpdateDto(is_verified=True))
        await self._trx.commit()
        await self._cache.delete(user_id)
        logger.info("Email verified for user %s", user_id)


class LoginInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        credentials: CredentialReader,
        password_hasher: PasswordHasher,
        email_token: EmailVerificationTokenStore,
        login_challenge: LoginChallengeStore,
        task_manager: TaskManager,
    ) -> None:
        self._user_reader = user_reader
        self._credentials = credentials
        self._password_hasher = password_hasher
        self._email_token = email_token
        self._login_challenge = login_challenge
        self._task_manager = task_manager

    async def __call__(self, email: str, password: str) -> str:
        user = await self._user_reader.read_by_email(email)
        if user is None or user.blocked:
            logger.info("Login failed: unknown email")
            raise InvalidCredentialsError()
        if not await self._password_hasher.verify(password, user.password_hash):
            logger.info("Login failed: bad password for user %s", user.id)
            raise InvalidCredentialsError()
        if not user.is_verified:
            current = await self._credentials.lock_user(user.id)
            if (
                current is None
                or current.blocked
                or current.email != email
                or current.password_hash != user.password_hash
            ):
                raise InvalidCredentialsError()
            user = current
            if not user.is_verified:
                logger.info("Login blocked: user %s not verified, resending", user.id)
                token = await self._email_token.create(user.id)
                await self._task_manager.send_confirmation(email, token)
                raise EmailNotVerifiedError()
        token, code = await self._login_challenge.create(
            user.id, user.email, user.login_credential
        )
        await self._task_manager.send_2fa(email, code)
        logger.info("Password accepted for user %s, 2FA challenge issued", user.id)
        return token


class Verify2faInteractor:
    def __init__(
        self,
        login_challenge: LoginChallengeStore,
        user_reader: UserReader,
        session_store: SessionStore,
        session_signer: SessionSigner,
    ) -> None:
        self._login_challenge = login_challenge
        self._user_reader = user_reader
        self._session_store = session_store
        self._session_signer = session_signer

    async def __call__(self, login_token: str, code: str, user_agent: str) -> str:
        email = await self._login_challenge.get_email(login_token)
        if email is None:
            logger.info("2FA verify failed: expired or unknown login challenge")
            raise LoginChallengeExpiredError()
        # This lookup bypasses the profile cache so it sees password changes.
        user = await self._user_reader.read_by_email(email)
        if user is None or not user.is_active:
            raise LoginChallengeExpiredError()
        raw_session = await self._session_store.complete_login(
            user.id,
            user.email,
            user_agent,
            login_token,
            code,
            user.login_credential,
            access_version=user.access_version,
        )
        logger.info("2FA verified, session created for user %s", user.id)
        return self._session_signer.sign(raw_session)


class AuthenticateInteractor:
    def __init__(
        self,
        session_signer: SessionSigner,
        session_store: SessionStore,
        accounts: AccountGateway,
    ) -> None:
        self._session_signer = session_signer
        self._session_store = session_store
        self._accounts = accounts

    async def __call__(self, signed_session: str) -> SessionDto | None:
        identity = await self.identify(signed_session)
        return identity[0] if identity is not None else None

    async def identify(self, signed_session: str) -> tuple[SessionDto, User] | None:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return None
        session = await self._session_store.get(raw_session)
        if session is None:
            return None
        try:
            user = await self._accounts.active_user(session.user_id)
        except RuleError as exc:
            if exc.code is not RuleCode.INACTIVE_SESSION:
                raise
            return None
        if not user.accepts_session(session.session_id, session.access_version):
            return None
        if not await self._session_store.update(raw_session):
            return None
        return session, user


class GetActiveSessionsInteractor:
    def __init__(self, session_store: SessionStore) -> None:
        self._session_store = session_store

    async def __call__(self, user: User) -> list[SessionDto]:
        sessions = await self._session_store.get_active_sessions(user.id)
        return [
            session
            for session in sessions
            if user.accepts_session(session.session_id, session.access_version)
        ]


class LogoutInteractor:
    def __init__(
        self, session_signer: SessionSigner, session_store: SessionStore
    ) -> None:
        self._session_signer = session_signer
        self._session_store = session_store

    async def __call__(self, signed_session: str) -> bool:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return False
        return await self._session_store.delete(raw_session)


class LogoutAllInteractor:
    def __init__(self, session_store: SessionStore) -> None:
        self._session_store = session_store

    async def __call__(self, user_id: str) -> list[str]:
        revoked = await self._session_store.delete_all(user_id)
        logger.info(
            "Logout-all revoked %d session(s) for user %s", len(revoked), user_id
        )
        return revoked


class LogoutAllExceptInteractor:
    def __init__(
        self, session_signer: SessionSigner, session_store: SessionStore
    ) -> None:
        self._session_signer = session_signer
        self._session_store = session_store

    async def __call__(self, user_id: str, signed_session: str) -> list[str]:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return []
        return await self._session_store.delete_all_except(user_id, raw_session)


class RequestPasswordResetInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        credentials: CredentialReader,
        reset_token: PasswordResetTokenStore,
        task_manager: TaskManager,
    ) -> None:
        self._user_reader = user_reader
        self._credentials = credentials
        self._reset_token = reset_token
        self._task_manager = task_manager

    async def __call__(self, email: str) -> None:
        user = await self._user_reader.read_by_email(email)
        if user is None:
            # Silent no-op by design (no account enumeration); logged for ops only.
            logger.info("Password reset requested for unknown email (no-op)")
            return
        # Serialize link issuance with an email edit and its token revocation.
        current = await self._credentials.lock_user(user.id)
        if current is None or current.email != email:
            return
        token = await self._reset_token.create_if_allowed(user.id)
        if token is None:
            return
        await self._task_manager.send_password_reset(email, token)
        logger.info("Password reset email enqueued for user %s", user.id)


class ResetPasswordInteractor:
    def __init__(
        self,
        reset_token: PasswordResetTokenStore,
        user_reader: CredentialReader,
        profile_cache: UserCacheInvalidator,
        user_updater: UserUpdater,
        password_hasher: PasswordHasher,
        password_validator: PasswordValidator,
        login_challenge: LoginChallengeStore,
        trx: TransactionManager,
    ) -> None:
        self._reset_token = reset_token
        self._user_reader = user_reader
        self._profile_cache = profile_cache
        self._user_updater = user_updater
        self._password_hasher = password_hasher
        self._password_validator = password_validator
        self._login_challenge = login_challenge
        self._trx = trx

    async def __call__(self, token: str, new_password: str) -> None:
        user_id = await self._reset_token.peek(token)
        if user_id is None:
            raise InvalidResetTokenError()
        user = await self._user_reader.lock_user(user_id)
        if user is None:
            raise UserNotFoundError()
        if await self._password_hasher.verify(new_password, user.password_hash):
            raise SamePasswordError()
        self._password_validator.validate(new_password, context=[user.email])
        password_hash = await self._password_hasher.hash(new_password)
        if await self._reset_token.consume(token) != user_id:
            raise InvalidResetTokenError()
        await self._user_updater.update(
            user_id, UserUpdateDto(password_hash=password_hash)
        )
        await self._login_challenge.invalidate(user_id)
        await self._trx.commit()
        await self._profile_cache.delete(user_id)
        logger.info("Password reset for user %s", user_id)


class ChangePasswordInteractor:
    def __init__(
        self,
        user_reader: CredentialReader,
        profile_cache: UserCacheInvalidator,
        user_updater: UserUpdater,
        password_hasher: PasswordHasher,
        password_validator: PasswordValidator,
        login_challenge: LoginChallengeStore,
        reset_token: PasswordResetTokenStore,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._profile_cache = profile_cache
        self._user_updater = user_updater
        self._password_hasher = password_hasher
        self._password_validator = password_validator
        self._login_challenge = login_challenge
        self._reset_token = reset_token
        self._trx = trx

    async def __call__(
        self,
        session: SessionDto,
        current_password: str,
        new_password: str,
    ) -> None:
        user_id = session.user_id
        user = await self._user_reader.lock_user(user_id)
        if user is None:
            raise UserNotFoundError()
        require(
            user.accepts_session(session.session_id, session.access_version),
            RuleCode.INACTIVE_SESSION,
        )
        if not await self._password_hasher.verify(current_password, user.password_hash):
            logger.info("Password change failed: wrong current pw for user %s", user_id)
            raise InvalidCredentialsError()
        if current_password == new_password:
            raise SamePasswordError()
        if await self._password_hasher.verify(new_password, user.password_hash):
            raise SamePasswordError()
        self._password_validator.validate(new_password, context=[user.email])
        password_hash = await self._password_hasher.hash(new_password)
        await self._user_updater.update(
            user_id,
            UserUpdateDto(
                password_hash=password_hash, retain_session_id=session.session_id
            ),
        )
        await self._reset_token.invalidate(user_id)
        await self._login_challenge.invalidate(user_id)
        await self._trx.commit()
        await self._profile_cache.delete(user_id)
        logger.info("Password changed for user %s", user_id)
