from collections.abc import AsyncIterator
from uuid import uuid7

from aiobotocore.client import AioBaseClient
from aiobotocore.session import get_session
from dishka import AnyOf, Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from taskiq import AsyncBroker

from fastapi_email_password.application.dto.photo import PhotoUploadPolicy
from fastapi_email_password.application.interactors.auth import (
    AuthenticateInteractor,
    ChangePasswordInteractor,
    CheckVerificationTokenInteractor,
    GetActiveSessionsInteractor,
    LoginInteractor,
    LogoutAllExceptInteractor,
    LogoutAllInteractor,
    LogoutInteractor,
    RegisterInteractor,
    RequestPasswordResetInteractor,
    ResetPasswordInteractor,
    Verify2faInteractor,
    VerifyEmailInteractor,
)
from fastapi_email_password.application.interactors.photo import (
    CompletePhotoUploadInteractor,
    DeletePhotoInteractor,
    GetPhotoUrlInteractor,
    RequestPhotoUploadInteractor,
)
from fastapi_email_password.application.interactors.product import (
    CreateProductInteractor,
    DeleteProductInteractor,
    GetProductInteractor,
    ListProductsInteractor,
    UpdateProductInteractor,
)
from fastapi_email_password.application.interactors.user import (
    DeleteUserAccountInteractor,
    GetUserProfileInteractor,
    ListUsersInteractor,
    UpdateUserProfileInteractor,
)
from fastapi_email_password.application.interfaces import (
    EmailGateway,
    EmailVerificationTokenStore,
    ImageConverter,
    LoginTokenStore,
    ObjectReader,
    ObjectRemover,
    ObjectWriter,
    PasswordHasher,
    PasswordResetTokenStore,
    PasswordValidator,
    ProductCache,
    ProductCacheInvalidator,
    ProductCacheReader,
    ProductDeleter,
    ProductReader,
    ProductSaver,
    ProductUpdater,
    PublicUrlBuilder,
    RateLimiter,
    SessionSigner,
    SessionStore,
    TaskManager,
    TransactionManager,
    TwoFactorCodes,
    UploadIntentStore,
    UploadUrlIssuer,
    UserCache,
    UserCacheInvalidator,
    UserCacheReader,
    UserDeleter,
    UserReader,
    UserSaver,
    UserUpdater,
    UUIDGenerator,
)
from fastapi_email_password.config.settings import Settings, get_settings
from fastapi_email_password.infrastructure.auth.password.hasher import (
    Argon2PasswordHasher,
)
from fastapi_email_password.infrastructure.auth.password.validator import (
    SimplePasswordValidator,
)
from fastapi_email_password.infrastructure.auth.session.signer import (
    ItsDangerousSessionSigner,
)
from fastapi_email_password.infrastructure.auth.session.store import RedisSessionStore
from fastapi_email_password.infrastructure.auth.twofa.code import RedisTwoFactorCodes
from fastapi_email_password.infrastructure.cache.product import RedisProductCache
from fastapi_email_password.infrastructure.cache.user import RedisUserCache
from fastapi_email_password.infrastructure.db.gateways.product import ProductDBGateway
from fastapi_email_password.infrastructure.db.gateways.user import UserDBGateway
from fastapi_email_password.infrastructure.email.client import ResendClient
from fastapi_email_password.infrastructure.email.http import (
    EmailHTTPClient,
    build_email_http_client,
)
from fastapi_email_password.infrastructure.gateways.cached_product import (
    CachedProductGateway,
)
from fastapi_email_password.infrastructure.gateways.cached_user import (
    CachedUserGateway,
)
from fastapi_email_password.infrastructure.images.webp import PillowImageConverter
from fastapi_email_password.infrastructure.rate_limiting.rate_limiter import (
    RedisRateLimiter,
)
from fastapi_email_password.infrastructure.storage.intent import (
    RedisUploadIntentStore,
)
from fastapi_email_password.infrastructure.storage.s3 import S3Storage
from fastapi_email_password.infrastructure.tasks.broker import broker
from fastapi_email_password.infrastructure.tasks.manager import TaskiqTaskManager
from fastapi_email_password.infrastructure.token.one_time import RedisOneTimeTokenStore

_EMAIL_VERIFY_NAMESPACE = "email_verify"
_LOGIN_NAMESPACE = "login"
_PASSWORD_RESET_NAMESPACE = "password_reset"  # noqa: S105


class SettingsProvider(Provider):
    @provide(scope=Scope.APP)
    def settings(self) -> Settings:
        return get_settings()


class DBProvider(Provider):
    @provide(scope=Scope.APP)
    async def session_factory(
        self, settings: Settings
    ) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
        engine = create_async_engine(
            url=str(settings.postgres.url),
            pool_size=settings.postgres.pool_size,
            pool_pre_ping=settings.postgres.pool_pre_ping,
            pool_recycle=settings.postgres.pool_recycle,
            max_overflow=settings.postgres.max_overflow,
        )
        session_maker = async_sessionmaker(engine, expire_on_commit=False)
        try:
            yield session_maker
        finally:
            await engine.dispose()


class DBSessionProvider(Provider):
    @provide(scope=Scope.REQUEST)
    async def get_session(
        self, factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AnyOf[AsyncSession, TransactionManager]]:

        async with factory() as session:
            yield session


class RedisProvider(Provider):
    @provide(scope=Scope.APP)
    async def client(self, settings: Settings) -> AsyncIterator[Redis]:
        client: Redis = Redis.from_url(settings.redis.url, decode_responses=True)
        try:
            yield client
        finally:
            await client.aclose()


class TaskiqBrokerProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_broker(self) -> AsyncIterator[AsyncBroker]:
        if not broker.is_worker_process:
            await broker.startup()
        yield broker
        if not broker.is_worker_process:
            await broker.shutdown()


class EmailHTTPClientProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_client(self, settings: Settings) -> AsyncIterator[EmailHTTPClient]:
        client = build_email_http_client(settings.resend)
        try:
            yield client
        finally:
            await client.aclose()


class EmailGatewayProvider(Provider):
    @provide(scope=Scope.APP)
    def get_gateway(self, client: EmailHTTPClient, settings: Settings) -> EmailGateway:
        return ResendClient(client=client, config=settings.resend)


class UserCacheProvider(Provider):
    @provide(scope=Scope.APP)
    def get_cache(
        self, redis: Redis, settings: Settings
    ) -> AnyOf[UserCache, UserCacheReader, UserCacheInvalidator]:
        return RedisUserCache(redis=redis, config=settings.cache)


class UserGatewayProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def gateway(
        self, session: AsyncSession, cache: UserCacheReader
    ) -> AnyOf[UserReader, UserSaver, UserUpdater, UserDeleter]:
        db_gateway = UserDBGateway(session)
        return CachedUserGateway(db_gateway, cache)


class UUIDGeneratorProvider(Provider):
    @provide(scope=Scope.APP)
    def get_generator(self) -> UUIDGenerator:
        return uuid7


class ProductCacheProvider(Provider):
    @provide(scope=Scope.APP)
    def get_cache(
        self, redis: Redis, settings: Settings
    ) -> AnyOf[ProductCache, ProductCacheReader, ProductCacheInvalidator]:
        return RedisProductCache(redis=redis, config=settings.cache)


class ProductGatewayProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def gateway(
        self, session: AsyncSession, cache: ProductCacheReader
    ) -> AnyOf[ProductReader, ProductSaver, ProductUpdater, ProductDeleter]:
        db_gateway = ProductDBGateway(session)
        return CachedProductGateway(db_gateway, cache)


class ProductInteractorProvider(Provider):
    create = provide(CreateProductInteractor, scope=Scope.REQUEST)
    get = provide(GetProductInteractor, scope=Scope.REQUEST)
    list = provide(ListProductsInteractor, scope=Scope.REQUEST)
    update = provide(UpdateProductInteractor, scope=Scope.REQUEST)
    delete = provide(DeleteProductInteractor, scope=Scope.REQUEST)


class UserProfileInteractorProvider(Provider):
    get = provide(GetUserProfileInteractor, scope=Scope.REQUEST)
    list = provide(ListUsersInteractor, scope=Scope.REQUEST)
    update = provide(UpdateUserProfileInteractor, scope=Scope.REQUEST)
    delete = provide(DeleteUserAccountInteractor, scope=Scope.REQUEST)


class S3ClientProvider(Provider):
    @provide(scope=Scope.APP)
    async def client(self, settings: Settings) -> AsyncIterator[AioBaseClient]:
        session = get_session()
        async with session.create_client(
            "s3",
            region_name=settings.s3.region,
            endpoint_url=settings.s3.endpoint_url.unicode_string(),
            aws_access_key_id=settings.s3.access_key.get_secret_value(),
            aws_secret_access_key=settings.s3.secret_key.get_secret_value(),
        ) as client:
            yield client


class S3StorageProvider(Provider):
    @provide(scope=Scope.APP)
    def storage(
        self, client: AioBaseClient, settings: Settings
    ) -> AnyOf[
        UploadUrlIssuer,
        PublicUrlBuilder,
        ObjectReader,
        ObjectWriter,
        ObjectRemover,
    ]:
        return S3Storage(client, settings.s3)


class UploadIntentStoreProvider(Provider):
    @provide(scope=Scope.APP)
    def store(self, redis: Redis, settings: Settings) -> UploadIntentStore:
        return RedisUploadIntentStore(redis, settings.s3)


class ImageConverterProvider(Provider):
    @provide(scope=Scope.APP)
    def converter(self, settings: Settings) -> ImageConverter:
        return PillowImageConverter(settings.s3.webp_quality)


class PhotoUploadPolicyProvider(Provider):
    @provide(scope=Scope.APP)
    def policy(self, settings: Settings) -> PhotoUploadPolicy:
        return PhotoUploadPolicy(
            allowed_content_types=frozenset(settings.s3.allowed_content_types),
            max_bytes=settings.s3.max_upload_bytes,
        )


class PhotoInteractorProvider(Provider):
    request = provide(RequestPhotoUploadInteractor, scope=Scope.REQUEST)
    complete = provide(CompletePhotoUploadInteractor, scope=Scope.REQUEST)
    get_url = provide(GetPhotoUrlInteractor, scope=Scope.REQUEST)
    delete = provide(DeletePhotoInteractor, scope=Scope.REQUEST)


class SessionStoreProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> SessionStore:
        return RedisSessionStore(redis, settings.session)


class SessionSignerProvider(Provider):
    @provide(scope=Scope.APP)
    def get_signer(self, settings: Settings) -> SessionSigner:
        return ItsDangerousSessionSigner(settings.session)


class PasswordHasherProvider(Provider):
    @provide(scope=Scope.APP)
    def get_hasher(self, settings: Settings) -> PasswordHasher:
        return Argon2PasswordHasher(settings.password)


class PasswordValidatorProvider(Provider):
    @provide(scope=Scope.APP)
    def get_validator(self, settings: Settings) -> PasswordValidator:
        return SimplePasswordValidator(settings.password)


class TwoFactorCodeProvider(Provider):
    @provide(scope=Scope.APP)
    def get_codes(self, redis: Redis, settings: Settings) -> TwoFactorCodes:
        return RedisTwoFactorCodes(redis, settings.auth)


class RateLimiterProvider(Provider):
    @provide(scope=Scope.APP)
    def get_limiter(self, redis: Redis) -> RateLimiter:
        return RedisRateLimiter(redis)


class TaskManagerProvider(Provider):
    @provide(scope=Scope.APP)
    def get_manager(self, broker: AsyncBroker) -> TaskManager:
        return TaskiqTaskManager(broker)


class EmailVerificationTokenProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(
        self, redis: Redis, settings: Settings
    ) -> EmailVerificationTokenStore:
        return RedisOneTimeTokenStore(
            redis,
            _EMAIL_VERIFY_NAMESPACE,
            settings.auth.verification_url_ttl_seconds,
        )


class LoginTokenProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> LoginTokenStore:
        return RedisOneTimeTokenStore(
            redis,
            _LOGIN_NAMESPACE,
            settings.auth.login_token_ttl_seconds,
        )


class PasswordResetTokenProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> PasswordResetTokenStore:
        return RedisOneTimeTokenStore(
            redis,
            _PASSWORD_RESET_NAMESPACE,
            settings.auth.password_reset_ttl_seconds,
        )


class AuthInteractorProvider(Provider):
    scope = Scope.REQUEST

    register = provide(RegisterInteractor)
    check_verification_token = provide(CheckVerificationTokenInteractor)
    verify_email = provide(VerifyEmailInteractor)
    login = provide(LoginInteractor)
    verify_2fa = provide(Verify2faInteractor)
    authenticate = provide(AuthenticateInteractor)
    get_active_sessions = provide(GetActiveSessionsInteractor)
    logout = provide(LogoutInteractor)
    logout_all = provide(LogoutAllInteractor)
    logout_all_except = provide(LogoutAllExceptInteractor)
    request_password_reset = provide(RequestPasswordResetInteractor)
    reset_password = provide(ResetPasswordInteractor)
    change_password = provide(ChangePasswordInteractor)
