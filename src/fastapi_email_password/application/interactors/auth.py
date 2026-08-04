from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.errors import (
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTwoFactorCodeError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    SamePasswordError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from fastapi_email_password.application.interfaces import (
    EmailVerificationTokenStore,
    LoginTokenStore,
    PasswordHasher,
    PasswordResetTokenStore,
    PasswordValidator,
    SessionSigner,
    SessionStore,
    TaskManager,
    TransactionManager,
    TwoFactorCodes,
    UserReader,
    UserSaver,
    UserUpdater,
    UUIDGenerator,
)

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.session import SessionDto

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
        self, email: str, password: str, first_name: str, last_name: str
    ) -> None:
        self._password_validator.validate(password, context=[email])
        password_hash = await self._password_hasher.hash(password)
        user = await self._user_saver.create(
            str(self._uuid_generator()),
            email,
            password_hash,
            first_name,
            last_name,
        )
        if user is None:
            logger.info("Registration rejected: email already in use")
            raise UserAlreadyExistsError()
        await self._trx.commit()
        logger.info("Registered new user %s", user.id)
        token = await self._email_token.create(user.id)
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
        user_reader: UserReader,
        user_updater: UserUpdater,
        trx: TransactionManager,
    ) -> None:
        self._email_token = email_token
        self._user_reader = user_reader
        self._user_updater = user_updater
        self._trx = trx

    async def __call__(self, token: str) -> None:
        user_id = await self._email_token.consume(token)
        if user_id is None:
            raise InvalidVerificationTokenError()
        user = await self._user_reader.read_by_id(user_id)
        if user is None:
            logger.warning("Email verification for missing user %s", user_id)
            raise UserNotFoundError()
        await self._user_updater.update(user_id, UserUpdateDto(is_verified=True))
        await self._trx.commit()
        logger.info("Email verified for user %s", user_id)


class LoginInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        password_hasher: PasswordHasher,
        email_token: EmailVerificationTokenStore,
        two_fa_code: TwoFactorCodes,
        login_token: LoginTokenStore,
        task_manager: TaskManager,
    ) -> None:
        self._user_reader = user_reader
        self._password_hasher = password_hasher
        self._email_token = email_token
        self._two_fa_code = two_fa_code
        self._login_token = login_token
        self._task_manager = task_manager

    async def __call__(self, email: str, password: str) -> str:
        user = await self._user_reader.read_by_email(email)
        if user is None:
            logger.info("Login failed: unknown email")
            raise InvalidCredentialsError()
        if not await self._password_hasher.verify(password, user.password_hash):
            logger.info("Login failed: bad password for user %s", user.id)
            raise InvalidCredentialsError()
        if not user.is_verified:
            logger.info("Login blocked: user %s not verified, resending", user.id)
            token = await self._email_token.create(user.id)
            await self._task_manager.send_confirmation(email, token)
            raise EmailNotVerifiedError()
        code = await self._two_fa_code.create_code(user.id)
        await self._task_manager.send_2fa(email, code)
        logger.info("Password accepted for user %s, 2FA challenge issued", user.id)
        return await self._login_token.create(user.id)


class Verify2faInteractor:
    def __init__(
        self,
        login_token: LoginTokenStore,
        two_fa_code: TwoFactorCodes,
        user_reader: UserReader,
        session_store: SessionStore,
        session_signer: SessionSigner,
    ) -> None:
        self._login_token = login_token
        self._two_fa_code = two_fa_code
        self._user_reader = user_reader
        self._session_store = session_store
        self._session_signer = session_signer

    async def __call__(self, login_token: str, code: str, user_agent: str) -> str:
        user_id = await self._login_token.peek(login_token)
        if user_id is None:
            logger.info("2FA verify failed: expired or unknown login challenge")
            raise LoginChallengeExpiredError()
        if not await self._two_fa_code.verify_code(code, user_id):
            logger.info("2FA verify failed: wrong code for user %s", user_id)
            raise InvalidTwoFactorCodeError()
        await self._login_token.consume(login_token)
        user = await self._user_reader.read_by_id(user_id)
        if user is None:
            logger.warning("2FA verify for missing user %s", user_id)
            raise UserNotFoundError()
        raw_session = await self._session_store.create(
            user_id, email=user.email, user_agent=user_agent
        )
        logger.info("2FA verified, session created for user %s", user_id)
        return self._session_signer.sign(raw_session)


class AuthenticateInteractor:
    def __init__(
        self, session_signer: SessionSigner, session_store: SessionStore
    ) -> None:
        self._session_signer = session_signer
        self._session_store = session_store

    async def __call__(self, signed_session: str) -> SessionDto | None:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return None
        session = await self._session_store.get(raw_session)
        if session is None:
            return None
        await self._session_store.update(raw_session)
        return session


class GetActiveSessionsInteractor:
    def __init__(self, session_store: SessionStore) -> None:
        self._session_store = session_store

    async def __call__(self, user_id: str) -> list[SessionDto]:
        return await self._session_store.get_active_sessions(user_id)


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
        reset_token: PasswordResetTokenStore,
        task_manager: TaskManager,
    ) -> None:
        self._user_reader = user_reader
        self._reset_token = reset_token
        self._task_manager = task_manager

    async def __call__(self, email: str) -> None:
        user = await self._user_reader.read_by_email(email)
        if user is None:
            # Silent no-op by design (no account enumeration); logged for ops only.
            logger.info("Password reset requested for unknown email (no-op)")
            return
        token = await self._reset_token.create(user.id)
        await self._task_manager.send_password_reset(email, token)
        logger.info("Password reset email enqueued for user %s", user.id)


class ResetPasswordInteractor:
    def __init__(
        self,
        reset_token: PasswordResetTokenStore,
        user_reader: UserReader,
        user_updater: UserUpdater,
        password_hasher: PasswordHasher,
        password_validator: PasswordValidator,
        session_store: SessionStore,
        trx: TransactionManager,
    ) -> None:
        self._reset_token = reset_token
        self._user_reader = user_reader
        self._user_updater = user_updater
        self._password_hasher = password_hasher
        self._password_validator = password_validator
        self._session_store = session_store
        self._trx = trx

    async def __call__(self, token: str, new_password: str) -> None:
        user_id = await self._reset_token.peek(token)
        if user_id is None:
            raise InvalidResetTokenError()
        user = await self._user_reader.read_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if await self._password_hasher.verify(new_password, user.password_hash):
            raise SamePasswordError()
        self._password_validator.validate(new_password, context=[user.email])
        await self._reset_token.consume(token)
        password_hash = await self._password_hasher.hash(new_password)
        await self._user_updater.update(
            user_id, UserUpdateDto(password_hash=password_hash)
        )
        await self._trx.commit()
        revoked = await self._session_store.delete_all(user_id)
        logger.info(
            "Password reset for user %s; revoked %d session(s)",
            user_id,
            len(revoked),
        )


class ChangePasswordInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        user_updater: UserUpdater,
        password_hasher: PasswordHasher,
        password_validator: PasswordValidator,
        session_store: SessionStore,
        session_signer: SessionSigner,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._user_updater = user_updater
        self._password_hasher = password_hasher
        self._password_validator = password_validator
        self._session_store = session_store
        self._session_signer = session_signer
        self._trx = trx

    async def __call__(
        self,
        user_id: str,
        current_password: str,
        new_password: str,
        signed_session: str,
    ) -> None:
        user = await self._user_reader.read_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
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
            user_id, UserUpdateDto(password_hash=password_hash)
        )
        await self._trx.commit()
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is not None:
            revoked = await self._session_store.delete_all_except(user_id, raw_session)
            logger.info(
                "Password changed for user %s; revoked %d other session(s)",
                user_id,
                len(revoked),
            )
