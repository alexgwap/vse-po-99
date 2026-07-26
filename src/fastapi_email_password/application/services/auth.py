from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi_email_password.dto.user import UserUpdateDto
    from fastapi_email_password.infra.auth.password.hasher import Argon2PasswordHasher
    from fastapi_email_password.infra.auth.password.validator import PasswordValidator
    from fastapi_email_password.infra.auth.session.repo import SessionData, SessionRepo
    from fastapi_email_password.infra.auth.session.signer import (
        ItsDangerousSessionSigner,
    )
    from fastapi_email_password.infra.auth.twofa.code import TFACodeRepo
    from fastapi_email_password.infra.db.repos.user import UserRepo
    from fastapi_email_password.infra.email import ResendClient
    from fastapi_email_password.infra.tasks.manager import TaskManager
    from fastapi_email_password.infra.token.one_time import OneTimeTokenRepo
    from fastapi_email_password.services.errors import (
        EmailNotVerifiedError,
        InvalidCredentialsError,
        InvalidResetTokenError,
        InvalidTwoFactorCodeError,
        InvalidVerificationTokenError,
        LoginChallengeExpiredError,
        UserAlreadyExistsError,
        UserNotFoundError,
    )


class AuthService:
    """Orchestrates the email/password + email-2FA auth flow.

    Sessions are handled in terms of the *signed* cookie value: methods that
    accept a session take the signed token and unsign it internally, and
    ``verify_2fa`` returns a signed token ready to drop into a cookie.
    """

    def __init__(
        self,
        user_repo: UserRepo,
        session_repo: SessionRepo,
        session_signer: ItsDangerousSessionSigner,
        password_hasher: Argon2PasswordHasher,
        password_validator: PasswordValidator,
        email_client: ResendClient,
        email_token: OneTimeTokenRepo,
        login_token: OneTimeTokenRepo,
        reset_token: OneTimeTokenRepo,
        two_fa_code: TFACodeRepo,
        task_manager: TaskManager,
    ) -> None:
        self._user_repo = user_repo
        self._session_repo = session_repo
        self._session_signer = session_signer
        self._password_hasher = password_hasher
        self._password_validator = password_validator
        self._email_client = email_client
        self._email_token = email_token
        self._login_token = login_token
        self._reset_token = reset_token
        self._two_fa_code = two_fa_code
        self._task_manager = task_manager

    async def signup(self, email: str, password: str) -> None:
        self._password_validator.validate(password, context=[email])
        password_hash = await self._password_hasher.hash(password)
        user = await self._user_repo.create(email, password_hash)
        if user is None:
            raise UserAlreadyExistsError()
        token = await self._email_token.create(user.id)
        await self._task_manager.send_confirmation(email, token)

    async def check_verification_token(self, token: str) -> int:
        user_id = await self._email_token.peek(token)
        if user_id is None:
            raise InvalidVerificationTokenError()
        return user_id

    async def verify_email(self, token: str) -> None:
        user_id = await self._email_token.consume(token)
        if user_id is None:
            raise InvalidVerificationTokenError()
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        await self._user_repo.update(user_id, UserUpdateDto(is_verified=True))

    async def signin(self, email: str, password: str) -> str:
        user = await self._user_repo.get_by_email(email)
        if user is None:
            raise InvalidCredentialsError()

        password_valid = await self._password_hasher.verify(
            password, user.password_hash
        )
        if not password_valid:
            raise InvalidCredentialsError()

        if not user.is_verified:
            token = await self._email_token.create(user.id)
            await self._task_manager.send_confirmation(email, token)
            raise EmailNotVerifiedError()

        code = await self._two_fa_code.create_code(user.id)
        await self._task_manager.send_2fa(email, code)
        return await self._login_token.create(user.id)

    async def verify_2fa(self, login_token: str, code: str) -> str:
        user_id = await self._login_token.peek(login_token)
        if user_id is None:
            raise LoginChallengeExpiredError()

        if not await self._two_fa_code.verify_code(code, user_id):
            raise InvalidTwoFactorCodeError()

        await self._login_token.consume(login_token)

        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        raw_session = await self._session_repo.create(user_id, email=user.email)
        return self._session_signer.sign(raw_session)

    async def authenticate(self, signed_session: str) -> SessionData | None:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return None
        session = await self._session_repo.get(raw_session)
        if session is None:
            return None
        await self._session_repo.update(raw_session)
        return session

    async def get_active_sessions(self, user_id: int) -> list[SessionData]:
        return await self._session_repo.get_active_sessions(user_id)

    async def logout(self, signed_session: str) -> bool:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return False
        return await self._session_repo.delete(raw_session)

    async def logout_all(self, user_id: int) -> list[str]:
        return await self._session_repo.delete_all(user_id)

    async def logout_all_except(self, user_id: int, signed_session: str) -> list[str]:
        raw_session = self._session_signer.unsign(signed_session)
        if raw_session is None:
            return []
        return await self._session_repo.delete_all_except(user_id, raw_session)

    async def request_password_reset(self, email: str) -> None:
        user = await self._user_repo.get_by_email(email)
        if user is None:
            return
        token = await self._reset_token.create(user.id)
        await self._task_manager.send_password_reset(email, token)

    async def reset_password(self, token: str, new_password: str) -> None:
        user_id = await self._reset_token.peek(token)
        if user_id is None:
            raise InvalidResetTokenError()
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        self._password_validator.validate(new_password, context=[user.email])
        await self._reset_token.consume(token)
        password_hash = await self._password_hasher.hash(new_password)
        await self._user_repo.update(
            user_id, UserUpdateDto(password_hash=password_hash)
        )
        await self._session_repo.delete_all(user_id)

    async def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
        signed_session: str,
    ) -> None:
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if not await self._password_hasher.verify(current_password, user.password_hash):
            raise InvalidCredentialsError()
        self._password_validator.validate(new_password, context=[user.email])
        password_hash = await self._password_hasher.hash(new_password)
        await self._user_repo.update(
            user_id, UserUpdateDto(password_hash=password_hash)
        )
        await self.logout_all_except(user_id, signed_session)
