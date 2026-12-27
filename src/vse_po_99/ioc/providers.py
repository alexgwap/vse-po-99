from collections.abc import AsyncIterator
from uuid import uuid7

from aiobotocore.client import AioBaseClient
from aiobotocore.session import get_session
from botocore.config import Config as BotocoreConfig
from dishka import AnyOf, Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from taskiq import AsyncBroker

from vse_po_99.application.interactors.account import (
    ChangeAccessInteractor,
    ConfirmEmailChangeInteractor,
    GetContactInteractor,
    GetPreferencesInteractor,
    ListAccountsInteractor,
    RequestEmailChangeInteractor,
    UpdateAccountProfileInteractor,
    UpdateContactInteractor,
    UpdatePreferencesInteractor,
)
from vse_po_99.application.interactors.address import (
    DeleteAddressInteractor,
    ListAddressesInteractor,
    SaveAddressInteractor,
)
from vse_po_99.application.interactors.auth import (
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
from vse_po_99.application.interactors.cart import (
    GetCartInteractor,
    GetFavoritesInteractor,
    MergeCartInteractor,
    RepeatOrderInteractor,
    SetCartItemInteractor,
    SetFavoriteInteractor,
)
from vse_po_99.application.interactors.order import (
    CancelOrderInteractor,
    ClaimOrderInteractor,
    CompleteDeliveryInteractor,
    ConfirmOrderInteractor,
    CreateOrderInteractor,
    DispatchOrderInteractor,
    DispatchOrdersInteractor,
    EditOrderInteractor,
    GetOrderInteractor,
    GetStaffOrderInteractor,
    IssuePickupInteractor,
    MarkOrderReadyInteractor,
    RecordMissedCallInteractor,
    ReleaseOrderInteractor,
    StartCookingInteractor,
)
from vse_po_99.application.interactors.product import (
    CreateProductInteractor,
    GetProductInteractor,
    ListProductsInteractor,
    ProcessMenuPhotoInteractor,
    ReplacePhotoInteractor,
    SetProductAvailabilityInteractor,
    UpdateProductInteractor,
)
from vse_po_99.application.interactors.report import (
    GetOrderCountsInteractor,
    GetOrderHistoryInteractor,
    GetOrderQueueInteractor,
    GetSalesReportInteractor,
    ListAuditEntriesInteractor,
)
from vse_po_99.application.interactors.restaurant import (
    GetHomeInteractor,
    GetPublicContentInteractor,
    SaveContentInteractor,
    UpdateRestaurantSettingsInteractor,
)
from vse_po_99.application.interactors.user import (
    DeleteUserAccountInteractor,
    GetUserProfileInteractor,
    ListUsersInteractor,
    UpdateUserProfileInteractor,
)
from vse_po_99.application.interfaces import (
    AccountGateway,
    AddressGateway,
    CartGateway,
    EmailChangeStore,
    EmailGateway,
    EmailVerificationTokenStore,
    ImageConverter,
    LoginChallengeStore,
    ObjectReader,
    ObjectRemover,
    ObjectWriter,
    OrderGateway,
    OrderPublisher,
    OrderReader,
    OrderWriter,
    PasswordHasher,
    PasswordResetTokenStore,
    PasswordValidator,
    ProductCache,
    ProductCacheInvalidator,
    ProductCacheReader,
    ProductCatalogReader,
    ProductReader,
    ProductSaver,
    ProductUpdater,
    PublicUrlBuilder,
    RateLimiter,
    ReportGateway,
    RestaurantGateway,
    SessionSigner,
    SessionStore,
    TaskManager,
    TransactionManager,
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
from vse_po_99.application.interfaces.photo_upload_store import (
    PhotoUploadStore,
)
from vse_po_99.application.interfaces.user_gateway import CredentialReader
from vse_po_99.config.settings import Settings, get_settings
from vse_po_99.controllers.amqp.order import receive
from vse_po_99.infrastructure.auth.password.hasher import (
    Argon2PasswordHasher,
)
from vse_po_99.infrastructure.auth.password.validator import (
    SimplePasswordValidator,
)
from vse_po_99.infrastructure.auth.session.signer import (
    ItsDangerousSessionSigner,
)
from vse_po_99.infrastructure.auth.session.store import RedisSessionStore
from vse_po_99.infrastructure.auth.twofa.code import (
    EmailCodes,
    RedisLoginChallengeStore,
)
from vse_po_99.infrastructure.cache.product import RedisProductCache
from vse_po_99.infrastructure.cache.restaurant import RedisRestaurantSettingsCache
from vse_po_99.infrastructure.cache.user import RedisUserCache
from vse_po_99.infrastructure.db.gateways.account import AccountDBGateway
from vse_po_99.infrastructure.db.gateways.address import AddressDBGateway
from vse_po_99.infrastructure.db.gateways.cart import CartDBGateway
from vse_po_99.infrastructure.db.gateways.order import OrderDBGateway
from vse_po_99.infrastructure.db.gateways.product import ProductDBGateway
from vse_po_99.infrastructure.db.gateways.report import ReportDBGateway
from vse_po_99.infrastructure.db.gateways.restaurant import (
    RestaurantDBGateway,
)
from vse_po_99.infrastructure.db.gateways.user import UserDBGateway
from vse_po_99.infrastructure.db.json import dump_db_json
from vse_po_99.infrastructure.email.client import ResendClient
from vse_po_99.infrastructure.email.http import build_email_http_client
from vse_po_99.infrastructure.email.mailbox import RedisMailbox
from vse_po_99.infrastructure.events import EventBus, Relay, Signals
from vse_po_99.infrastructure.gateways.cached_catalog import (
    CachedCatalogGateway,
    CatalogReadLocks,
)
from vse_po_99.infrastructure.gateways.cached_product import (
    CachedProductGateway,
)
from vse_po_99.infrastructure.gateways.cached_restaurant import CachedRestaurantGateway
from vse_po_99.infrastructure.gateways.cached_user import (
    CachedUserGateway,
)
from vse_po_99.infrastructure.images.webp import PillowImageConverter
from vse_po_99.infrastructure.rate_limiting.rate_limiter import (
    RedisRateLimiter,
)
from vse_po_99.infrastructure.storage.photo_upload import (
    RedisPhotoUploadStore,
)
from vse_po_99.infrastructure.storage.s3 import S3Storage
from vse_po_99.infrastructure.tasks.broker import broker
from vse_po_99.infrastructure.tasks.manager import TaskiqTaskManager
from vse_po_99.infrastructure.token.one_time import (
    RedisEmailLinkTokenStore,
)

# Rotate the email-link namespaces because old links have no per-user index.
_EMAIL_VERIFY_NAMESPACE = "email_verify:v2"
_PASSWORD_RESET_NAMESPACE = "password_reset:v2"  # noqa: S105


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
            hide_parameters=True,
            json_serializer=dump_db_json,
            connect_args={
                "command_timeout": 15,
                "timeout": 5,
                "server_settings": {"timezone": "UTC"},
            },
            pool_timeout=5,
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
        client: Redis = Redis.from_url(
            settings.redis.url,
            decode_responses=True,
            socket_connect_timeout=3,
            socket_timeout=5,
        )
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


class EmailGatewayProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_gateway(
        self, settings: Settings, redis: Redis
    ) -> AsyncIterator[EmailGateway]:
        if settings.resend.local_mailbox:
            yield RedisMailbox(redis)
            return
        async with build_email_http_client(settings.resend) as client:
            yield ResendClient(client=client, config=settings.resend)


class UserCacheProvider(Provider):
    @provide(scope=Scope.APP)
    def get_cache(
        self, redis: Redis, settings: Settings
    ) -> AnyOf[UserCache, UserCacheReader, UserCacheInvalidator]:
        return RedisUserCache(redis=redis, config=settings.cache)


class UserGatewayProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def credentials(self, session: AsyncSession) -> CredentialReader:
        return UserDBGateway(session)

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
    catalog_locks = provide(CatalogReadLocks, scope=Scope.APP)

    @provide(scope=Scope.REQUEST)
    def catalog(
        self,
        gateway: ProductDBGateway,
        redis: Redis,
        settings: Settings,
        locks: CatalogReadLocks,
    ) -> ProductCatalogReader:
        return CachedCatalogGateway(gateway, redis, settings.cache, locks)

    gateway = provide(
        ProductDBGateway,
        scope=Scope.REQUEST,
        provides=AnyOf[ProductDBGateway, ProductUpdater, ProductSaver],
    )

    @provide(scope=Scope.REQUEST)
    def reader(
        self, gateway: ProductDBGateway, cache: ProductCacheReader
    ) -> ProductReader:
        return CachedProductGateway(gateway, cache)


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
            config=BotocoreConfig(
                connect_timeout=3,
                read_timeout=10,
                retries={"total_max_attempts": 2},
                signature_version="s3v4",
            ),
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


class ImageConverterProvider(Provider):
    @provide(scope=Scope.APP)
    def converter(self, settings: Settings) -> ImageConverter:
        return PillowImageConverter(settings.s3.webp_quality)


class SessionStoreProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> SessionStore:
        return RedisSessionStore(redis, settings.session, settings.auth)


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
        return RedisEmailLinkTokenStore(
            redis,
            _EMAIL_VERIFY_NAMESPACE,
            settings.auth.verification_url_ttl_seconds,
        )


class LoginChallengeProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> LoginChallengeStore:
        return RedisLoginChallengeStore(redis, settings.auth)


class PasswordResetTokenProvider(Provider):
    @provide(scope=Scope.APP)
    def get_store(self, redis: Redis, settings: Settings) -> PasswordResetTokenStore:
        return RedisEmailLinkTokenStore(
            redis,
            _PASSWORD_RESET_NAMESPACE,
            settings.auth.password_reset_ttl_seconds,
            cooldown_seconds=settings.auth.password_reset_resend_cooldown_seconds,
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


class OrderEventProvider(Provider):
    signals = provide(Signals, scope=Scope.APP)
    relay = provide(Relay, scope=Scope.REQUEST, provides=AnyOf[Relay, OrderPublisher])

    @provide(scope=Scope.APP)
    async def bus(self, settings: Settings) -> AsyncIterator[EventBus]:
        bus = EventBus(str(settings.rabbit.url), receive)
        try:
            yield bus
        finally:
            await bus.broker.stop()


class EmailChangeStoreProvider(Provider):
    codes = provide(EmailCodes, scope=Scope.REQUEST, provides=EmailChangeStore)


class ProductInteractorProvider(Provider):
    uploads = provide(RedisPhotoUploadStore, scope=Scope.APP, provides=PhotoUploadStore)
    process_photo = provide(ProcessMenuPhotoInteractor, scope=Scope.REQUEST)
    create_product = provide(CreateProductInteractor, scope=Scope.REQUEST)
    update_product = provide(UpdateProductInteractor, scope=Scope.REQUEST)
    get_product = provide(GetProductInteractor, scope=Scope.REQUEST)
    list_products = provide(ListProductsInteractor, scope=Scope.REQUEST)
    set_product_availability = provide(
        SetProductAvailabilityInteractor, scope=Scope.REQUEST
    )
    replace_photo = provide(ReplacePhotoInteractor, scope=Scope.REQUEST)


class AccountGatewayProvider(Provider):
    gateway = provide(AccountDBGateway, scope=Scope.REQUEST, provides=AccountGateway)


class AccountInteractorProvider(Provider):
    list_accounts = provide(ListAccountsInteractor, scope=Scope.REQUEST)
    change_access = provide(ChangeAccessInteractor, scope=Scope.REQUEST)
    update_profile = provide(UpdateAccountProfileInteractor, scope=Scope.REQUEST)
    get_contact = provide(GetContactInteractor, scope=Scope.REQUEST)
    update_contact = provide(UpdateContactInteractor, scope=Scope.REQUEST)
    request_email_change = provide(RequestEmailChangeInteractor, scope=Scope.REQUEST)
    confirm_email_change = provide(ConfirmEmailChangeInteractor, scope=Scope.REQUEST)
    get_preferences = provide(GetPreferencesInteractor, scope=Scope.REQUEST)
    update_preferences = provide(UpdatePreferencesInteractor, scope=Scope.REQUEST)


class CartGatewayProvider(Provider):
    gateway = provide(CartDBGateway, scope=Scope.REQUEST, provides=CartGateway)


class CartInteractorProvider(Provider):
    merge_cart = provide(MergeCartInteractor, scope=Scope.REQUEST)
    get_cart = provide(GetCartInteractor, scope=Scope.REQUEST)
    set_cart_item = provide(SetCartItemInteractor, scope=Scope.REQUEST)
    get_favorites = provide(GetFavoritesInteractor, scope=Scope.REQUEST)
    set_favorite = provide(SetFavoriteInteractor, scope=Scope.REQUEST)
    repeat_order = provide(RepeatOrderInteractor, scope=Scope.REQUEST)


class AddressGatewayProvider(Provider):
    gateway = provide(AddressDBGateway, scope=Scope.REQUEST, provides=AddressGateway)


class AddressInteractorProvider(Provider):
    list_addresses = provide(ListAddressesInteractor, scope=Scope.REQUEST)
    save_address = provide(SaveAddressInteractor, scope=Scope.REQUEST)
    delete_address = provide(DeleteAddressInteractor, scope=Scope.REQUEST)


class RestaurantGatewayProvider(Provider):
    db_gateway = provide(RestaurantDBGateway, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    def settings_cache(
        self, redis: Redis, settings: Settings
    ) -> RedisRestaurantSettingsCache:
        return RedisRestaurantSettingsCache(redis, settings.cache)

    @provide(scope=Scope.REQUEST)
    def gateway(
        self, gateway: RestaurantDBGateway, cache: RedisRestaurantSettingsCache
    ) -> RestaurantGateway:
        return CachedRestaurantGateway(gateway, cache)


class RestaurantInteractorProvider(Provider):
    get_home = provide(GetHomeInteractor, scope=Scope.REQUEST)
    get_public_content = provide(GetPublicContentInteractor, scope=Scope.REQUEST)
    update_restaurant_settings = provide(
        UpdateRestaurantSettingsInteractor, scope=Scope.REQUEST
    )
    save_content = provide(SaveContentInteractor, scope=Scope.REQUEST)


class OrderGatewayProvider(Provider):
    gateway = provide(
        OrderDBGateway,
        scope=Scope.REQUEST,
        provides=AnyOf[OrderGateway, OrderReader, OrderWriter],
    )


class OrderInteractorProvider(Provider):
    get_order = provide(GetOrderInteractor, scope=Scope.REQUEST)
    get_staff_order = provide(GetStaffOrderInteractor, scope=Scope.REQUEST)
    create_order = provide(CreateOrderInteractor, scope=Scope.REQUEST)
    claim_order = provide(ClaimOrderInteractor, scope=Scope.REQUEST)
    release_order = provide(ReleaseOrderInteractor, scope=Scope.REQUEST)
    record_missed_call = provide(RecordMissedCallInteractor, scope=Scope.REQUEST)
    start_cooking = provide(StartCookingInteractor, scope=Scope.REQUEST)
    mark_order_ready = provide(MarkOrderReadyInteractor, scope=Scope.REQUEST)
    dispatch_order = provide(DispatchOrderInteractor, scope=Scope.REQUEST)
    complete_delivery = provide(CompleteDeliveryInteractor, scope=Scope.REQUEST)
    issue_pickup = provide(IssuePickupInteractor, scope=Scope.REQUEST)
    cancel_order = provide(CancelOrderInteractor, scope=Scope.REQUEST)
    confirm_order = provide(ConfirmOrderInteractor, scope=Scope.REQUEST)
    edit_order = provide(EditOrderInteractor, scope=Scope.REQUEST)
    dispatch_orders = provide(DispatchOrdersInteractor, scope=Scope.REQUEST)


class ReportGatewayProvider(Provider):
    gateway = provide(ReportDBGateway, scope=Scope.REQUEST, provides=ReportGateway)


class ReportInteractorProvider(Provider):
    get_order_counts = provide(GetOrderCountsInteractor, scope=Scope.REQUEST)
    get_order_queue = provide(GetOrderQueueInteractor, scope=Scope.REQUEST)
    get_order_history = provide(GetOrderHistoryInteractor, scope=Scope.REQUEST)
    get_sales_report = provide(GetSalesReportInteractor, scope=Scope.REQUEST)
    list_audit_entries = provide(ListAuditEntriesInteractor, scope=Scope.REQUEST)
