# Graph Report - vse-po-99  (2026-12-28)

## Corpus Check
- 285 files · ~62,135 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 5, .example 3, .ini 1)

## Summary
- 2903 nodes · 8442 edges · 172 communities (118 shown, 54 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1005 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fcfb95ec`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- routers/product.py
- routers/account.py
- RestaurantDBGateway
- TransactionManager
- environment
- with
- test_two_commands_with_same_version_serialize
- routers/order.py
- storage/s3.py
- options
- support/postgres.py
- Shop
- require
- RestaurantSettings
- validator.py
- orders.py
- UserUpdateDto
- pg
- routers/auth.py
- env
- AccountDBGateway
- User
- depends_on
- Role
- caddy
- rate_limiting/rate_limiter.py
- x-app
- logging
- services
- postgres
- interactors/auth.py
- RedisSessionStore
- test_shop.py
- environment
- change_cart
- backend
- CartDBGateway
- backend
- migrator
- httpx
- v1/schemas/order.py
- interactors/user.py
- decimal
- caddy
- services
- dto/order.py
- Settings
- pg
- worker
- .get_session
- integration.sh
- User
- decimal
- routers/address.py
- redis
- interactors/product.py
- CacheConfig
- asyncio
- routers/user.py
- TaskiqTaskManager
- support/http.py
- grants
- RestaurantGateway
- routers/events.py
- proxy
- OrderSummaryResponse
- gateways/product.py
- vse-po-99
- rabbitmq
- RedisPhotoUploadStore
- main.py
- environment
- email.py
- store.py
- postgres
- ci-cd.yml
- jobs
- email/__init__.py
- RequestIdTaskiqMiddleware
- x-app
- PillowImageConverter
- TaskManager
- healthcheck
- scheduler
- .__call__
- migrator
- Base
- deploy
- test_router.py
- publish
- cached_catalog.py
- rabbitmq
- FailureResponse
- typing
- SessionDto
- typing
- test_one_challenge_creates_one_session_under_concurrent_redemption
- bucket
- exception_handlers.py
- routers/order.py
- templates.py
- LoggingConfig
- redis
- environment
- AppConfig
- ProductDBGateway
- steps
- address
- RedisMailbox
- updates
- docker-compose.e2e.yml
- test_relay_republishes_same_message_when_mark_sent_fails
- backend-second
- RedisEmailLinkTokenStore
- providers.py
- ItsDangerousSessionSigner
- test_photo.py
- UserCacheInvalidator
- worker.py
- image
- uuid
- scheduler
- QueueResponse
- SessionDto
- RedisUserCache
- EventBus
- RequestIdFilter
- deploy-vps.sh
- json
- env.py
- test_deployment.py
- SessionDto
- RuleError
- json_formatter.py
- test_rate_limit_identity_and_sensitive_budgets
- on
- gateways/order.py

## God Nodes (most connected - your core abstractions)
1. `User` - 122 edges
2. `Settings` - 61 edges
3. `RuleError` - 57 edges
4. `Role` - 57 edges
5. `require()` - 56 edges
6. `get_providers()` - 48 edges
7. `TransactionManager` - 44 edges
8. `OrderDto` - 40 edges
9. `Order` - 38 edges
10. `RuleCode` - 32 edges

## Surprising Connections (you probably didn't know these)
- `test_response_lost_after_commit_is_recoverable_without_duplicate_event()` --uses--> `CreateOrderInteractor`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/application/interactors/order.py
- `Shop` --uses--> `CreateOrderInteractor`  [INFERRED]
  tests/support/orders.py → src/vse_po_99/application/interactors/order.py
- `test_checkout_retry_preserves_new_basket_and_rejects_changed_body()` --uses--> `CartItem`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/infrastructure/db/models/cart.py
- `test_concurrent_checkout_consumes_one_basket()` --uses--> `CartItem`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/infrastructure/db/models/cart.py
- `test_response_lost_after_commit_is_recoverable_without_duplicate_event()` --uses--> `CartItem`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/infrastructure/db/models/cart.py

## Import Cycles
- 2-file cycle: `src/vse_po_99/infrastructure/email/__init__.py -> src/vse_po_99/infrastructure/email/client.py -> src/vse_po_99/infrastructure/email/__init__.py`

## Communities (172 total, 54 thin omitted)

### Community 0 - "routers/product.py"
Cohesion: 0.15
Nodes (11): availability(), catalog(), create_product(), edit_product(), full_menu(), product(), replace_photo(), staff_product() (+3 more)

### Community 1 - "routers/account.py"
Cohesion: 0.05
Nodes (37): AccessDto, AccountDto, AccountProfileUpdateDto, ChangeAccessDto, ChangeEmailDto, ContactDto, ContactInfoDto, PreferencesDto (+29 more)

### Community 2 - "RestaurantDBGateway"
Cohesion: 0.17
Nodes (10): default_restaurant_settings(), RedisRestaurantSettingsCache, RestaurantDBGateway, CachedRestaurantGateway, test_settings_refill_uses_generation_after_waiting_for_write(), test_settings_cache_hit_preview_and_immediate_invalidation(), cached(), test_settings_read_falls_back_and_failed_invalidation_rolls_back() (+2 more)

### Community 3 - "TransactionManager"
Cohesion: 0.13
Nodes (13): CartDto, CartItemDto, FavoriteDto, FavoritesDto, RepeatOrderDto, GetCartInteractor, GetFavoritesInteractor, MergeCartInteractor (+5 more)

### Community 4 - "environment"
Cohesion: 0.21
Nodes (35): environment, VSE_PO_99__APP__ADMIN_API_PREFIX, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__CORS_EXTRA_ORIGINS, VSE_PO_99__APP__STAFF_API_PREFIX, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__LOG__JSON_LOGS (+27 more)

### Community 5 - "with"
Cohesion: 0.08
Nodes (25): with, cache-dependency-glob, cache-from, cache-to, compression-level, context, create-storage-record, enable-cache (+17 more)

### Community 6 - "test_two_commands_with_same_version_serialize"
Cohesion: 0.29
Nodes (9): test_response_lost_after_commit_is_recoverable_without_duplicate_event(), after_commit(), test_two_commands_with_same_version_serialize(), ready_order(), test_report_period_starts_at_tyumen_midnight_and_excludes_next_day(), test_report_reconciles_exact_cents_and_historical_payment_author(), CheckoutFactory, delivery_address() (+1 more)

### Community 7 - "routers/order.py"
Cohesion: 0.11
Nodes (23): cancel(), checkout(), claim(), complete(), confirm(), cook(), customer_order(), dispatch() (+15 more)

### Community 8 - "storage/s3.py"
Cohesion: 0.11
Nodes (11): ObjectMeta, PresignedUpload, ObjectReader, ObjectRemover, ObjectWriter, PublicUrlBuilder, StorageUnavailableError, UploadUrlIssuer (+3 more)

### Community 9 - "options"
Cohesion: 0.09
Nodes (28): logging, logging, migrator, command, cpus, depends_on, image, logging (+20 more)

### Community 10 - "support/postgres.py"
Cohesion: 0.08
Nodes (9): test_recipe_check_guards_commit_and_preserves_previous_recipe(), test_runtime_permissions_and_owner_history_guards(), pg_sessions(), postgres_cluster(), postgres_database(), PostgresCluster, redis_client(), redis_socket() (+1 more)

### Community 11 - "Shop"
Cohesion: 0.23
Nodes (3): OrderPublisher, OutboxReadback, Shop

### Community 12 - "require"
Cohesion: 0.13
Nodes (11): require(), RuleCode, OpeningHours, RestaurantSettingsCacheReadError, has_other_active_admin(), lock_admin_access(), lock_existing_account(), UserDBMapper (+3 more)

### Community 13 - "RestaurantSettings"
Cohesion: 0.10
Nodes (15): HomeDto, RestaurantSettingsDto, GetHomeInteractor, UpdateRestaurantSettingsInteractor, configure(), get_content(), home(), page() (+7 more)

### Community 14 - "validator.py"
Cohesion: 0.13
Nodes (7): PasswordPolicyError, PasswordConfig, Argon2PasswordHasher, _verify(), _context_tokens(), SimplePasswordValidator, test_password_rule_diagnostics()

### Community 15 - "orders.py"
Cohesion: 0.10
Nodes (4): pg_shop(), OrderFactory, ProductFactory, UserFactory

### Community 16 - "UserUpdateDto"
Cohesion: 0.13
Nodes (11): UserUpdateDto, AuthError, InvalidResetTokenError, InvalidVerificationTokenError, SamePasswordError, UserNotFoundError, ChangePasswordInteractor, ResetPasswordInteractor (+3 more)

### Community 17 - "pg"
Cohesion: 0.10
Nodes (26): POSTGRES_DB, POSTGRES_PASSWORD, REDISCLI_AUTH, TZ, interval, retries, test, command (+18 more)

### Community 18 - "routers/auth.py"
Cohesion: 0.09
Nodes (22): RequestPasswordResetInteractor, change_password(), check_verification_token(), login(), logout(), logout_all(), logout_others(), register() (+14 more)

### Community 19 - "env"
Cohesion: 0.11
Nodes (19): API_HOST, APP_IMAGE, FRONTEND_ORIGIN, GH_TOKEN, GHCR_TOKEN, PROD_ENV, R2_BUCKET, R2_ENDPOINT (+11 more)

### Community 20 - "AccountDBGateway"
Cohesion: 0.15
Nodes (8): AccountDBGateway, test_revocation_denies_new_request_while_authenticated_claim_finishes(), claim(), test_waiting_admin_rechecks_access_before_mutation(), change_as_peer(), test_last_active_admin_cannot_delete_account(), test_delete_own_account_over_http(), redis()

### Community 21 - "User"
Cohesion: 0.08
Nodes (20): AuditEntryDto, OrderQueueDto, OrderQueuePageDto, ReportPeriodDto, SalesReportDto, GetOrderCountsInteractor, GetOrderHistoryInteractor, GetOrderQueueInteractor (+12 more)

### Community 22 - "depends_on"
Cohesion: 0.30
Nodes (12): depends_on, condition, bucket, migrator, rabbitmq, redis, condition, condition (+4 more)

### Community 23 - "Role"
Cohesion: 0.18
Nodes (7): OrderMessage, Role, available_actions(), Order, OrderAction, OrderChanged, UserCacheSchema

### Community 24 - "caddy"
Cohesion: 0.08
Nodes (26): condition, create_host_path, cap_drop, command, cpus, depends_on, env_file, environment (+18 more)

### Community 25 - "rate_limiting/rate_limiter.py"
Cohesion: 0.18
Nodes (6): RedisRateLimiter, clock(), test_concurrent_same_timestamp_consumes_exact_budget(), test_idle_key_expires_and_new_request_is_allowed(), test_ip_and_endpoint_have_separate_budget(), test_window_excludes_exact_left_boundary()

### Community 26 - "x-app"
Cohesion: 0.07
Nodes (27): configs, rabbitmq, name, content, services, volumes, cache, pgdata (+19 more)

### Community 27 - "logging"
Cohesion: 0.28
Nodes (4): get_request_id(), reset_request_id(), set_request_id(), UtcFormatter

### Community 28 - "services"
Cohesion: 0.08
Nodes (24): command, depends_on, image, volumes, depends_on, image, networks, ports (+16 more)

### Community 29 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, ports, volumes, postgres

### Community 30 - "interactors/auth.py"
Cohesion: 0.10
Nodes (14): UserCreateDto, InvalidCredentialsError, LoginInteractor, RegisterInteractor, Verify2faInteractor, PasswordHasher, PasswordValidator, CredentialReader (+6 more)

### Community 31 - "RedisSessionStore"
Cohesion: 0.18
Nodes (8): InvalidTwoFactorCodeError, LoginChallengeExpiredError, _build_session_key(), _build_user_key(), _hash(), RedisSessionStore, _session_key_prefix(), test_one_challenge_creates_one_session_under_concurrent_redemption()

### Community 32 - "test_shop.py"
Cohesion: 0.06
Nodes (44): get_settings(), receive(), Signals, test_delayed_photo_job_keeps_newer_published_photo(), publish(), shop(), login(), test_admin_edits_account_profile() (+36 more)

### Community 33 - "environment"
Cohesion: 0.42
Nodes (22): environment, environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__HOST, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER (+14 more)

### Community 34 - "change_cart"
Cohesion: 0.12
Nodes (10): cart(), change_cart(), favorite(), favorites(), repeat(), CartResponse, DifferenceResponse, FavoritesResponse (+2 more)

### Community 35 - "backend"
Cohesion: 0.13
Nodes (15): build, cap_drop, command, cpus, image, init, mem_limit, pull_policy (+7 more)

### Community 36 - "CartDBGateway"
Cohesion: 0.20
Nodes (8): CartLine, CartMerge, OrderedLine, PriceChange, repeat_order(), CartDBGateway, visible(), test_repeat_caps_legacy_quantity_and_reports_changes_in_order()

### Community 37 - "backend"
Cohesion: 0.57
Nodes (8): healthcheck, interval, retries, test, timeout, healthcheck, healthcheck, healthcheck

### Community 38 - "migrator"
Cohesion: 0.25
Nodes (8): postgres, build, command, depends_on, image, init, condition, migrator

### Community 39 - "httpx"
Cohesion: 0.10
Nodes (11): ResendConfig, api_error_from_response(), ResendAPIError, ResendError, ResendWebhookVerificationError, build_email_http_client(), ResendEvent, ResendEventType (+3 more)

### Community 40 - "v1/schemas/order.py"
Cohesion: 0.08
Nodes (19): VerifyEmailRequest, AddressRequest, SaveAddressRequest, CartItemRequest, CartItemResponse, ProductQuantityRequest, RequestModel, CreateOrderRequest (+11 more)

### Community 41 - "interactors/user.py"
Cohesion: 0.08
Nodes (8): CheckVerificationTokenInteractor, DeleteUserAccountInteractor, ListUsersInteractor, EmailChangeStore, EmailVerificationTokenStore, LoginChallengeStore, PasswordResetTokenStore, test_delete_account_cleans_session_data_only_after_commit()

### Community 42 - "decimal"
Cohesion: 0.17
Nodes (8): Product, ProductComponent, ProductKind, ProductCacheSchema, ProductDBMapper, test_product_rejects_invalid_catalog_state(), test_published_bundle_retains_recipe_order(), test_recipe_requires_positive_portions()

### Community 43 - "caddy"
Cohesion: 0.14
Nodes (14): condition, depends_on, image, networks, ports, volumes, ip_range, subnet (+6 more)

### Community 44 - "services"
Cohesion: 0.12
Nodes (17): build, image, init, networks, ports, S3_IGNORE_SUBDOMAIN_BUCKETNAME, environment, image (+9 more)

### Community 45 - "dto/order.py"
Cohesion: 0.10
Nodes (14): CreateOrderDto, CustomerOrderDto, OrderItemDto, OrderQuoteDto, PhoneOrderDto, StaffOrderDto, found(), CreateOrderInteractor (+6 more)

### Community 46 - "Settings"
Cohesion: 0.18
Nodes (10): AuthenticateInteractor, RateLimiterUnavailableError, Settings, get_optional_user(), get_session_token(), get_user(), identify_session(), require_user() (+2 more)

### Community 47 - "pg"
Cohesion: 0.20
Nodes (19): depends_on, image, depends_on, condition, bucket, grants, pg, rabbit (+11 more)

### Community 48 - "worker"
Cohesion: 0.13
Nodes (15): worker, build, cap_drop, command, cpus, image, init, mem_limit (+7 more)

### Community 49 - ".get_session"
Cohesion: 0.29
Nodes (3): DBProvider, DBSessionProvider, UserGatewayProvider

### Community 50 - "integration.sh"
Cohesion: 0.09
Nodes (22): PATH, integration.sh script, VSE_PO_99__APP__RATE_LIMIT_ENABLED, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__HOST, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER, VSE_PO_99__RABBIT__HOST (+14 more)

### Community 51 - "User"
Cohesion: 0.17
Nodes (3): User, UserDBGateway, test_delete_scrubs_account_and_retains_order_history()

### Community 52 - "decimal"
Cohesion: 0.14
Nodes (6): ProductCache, ProductCacheInvalidator, ProductCacheReader, ProductReader, CachedProductGateway, test_late_product_fill_cannot_overwrite_current_generation()

### Community 53 - "routers/address.py"
Cohesion: 0.16
Nodes (10): AddressDto, SaveAddressDto, SavedAddressDto, DeleteAddressInteractor, ListAddressesInteractor, SaveAddressInteractor, AddressGateway, AddressDBGateway (+2 more)

### Community 54 - "redis"
Cohesion: 0.18
Nodes (11): REDISCLI_AUTH, command, cpus, environment, image, logging, mem_limit, restart (+3 more)

### Community 55 - "interactors/product.py"
Cohesion: 0.09
Nodes (17): AvailabilityDto, PhotoKeyDto, ProductAvailabilityDto, ProductCardDto, ProductCreateDto, ProductUpdateDto, ReplacePhotoDto, CreateProductInteractor (+9 more)

### Community 56 - "CacheConfig"
Cohesion: 0.16
Nodes (4): CacheConfig, catalog_generation_key(), RedisProductCache, test_cache_prefixes_are_namespaced_strings()

### Community 57 - "asyncio"
Cohesion: 0.16
Nodes (19): test_email_change_and_password_reset_revoke_existing_sessions(), bootstrap_admin(), check_outbox_recovery(), check_photo_retry(), retries_announced(), compose(), outbox_counts(), paused_service() (+11 more)

### Community 58 - "routers/user.py"
Cohesion: 0.21
Nodes (5): delete_me(), get_me(), update_me(), UserProfileResponse, UserProfileUpdateRequest

### Community 60 - "support/http.py"
Cohesion: 0.28
Nodes (3): app(), photo_server(), PhotoUpload

### Community 61 - "grants"
Cohesion: 0.12
Nodes (17): migrator, PGPASSWORD, S3_IGNORE_SUBDOMAIN_BUCKETNAME, TZ, VSE_PO_99_RUNTIME_PASSWORD, command, depends_on, environment (+9 more)

### Community 62 - "RestaurantGateway"
Cohesion: 0.20
Nodes (5): ContentDto, SaveContentDto, GetPublicContentInteractor, SaveContentInteractor, RestaurantGateway

### Community 63 - "routers/events.py"
Cohesion: 0.18
Nodes (5): check(), load_counts(), updates(), stream(), PaginationParams

### Community 64 - "proxy"
Cohesion: 0.15
Nodes (17): networks, networks, ip_range, subnet, internal, gw_priority, gw_priority, config (+9 more)

### Community 65 - "OrderSummaryResponse"
Cohesion: 0.13
Nodes (7): DispatchErrorResponse, DispatchSuccessResponse, KitchenItemResponse, OrderItemResponse, OrderQuoteResponse, OrderResponse, OrderSummaryResponse

### Community 66 - "gateways/product.py"
Cohesion: 0.37
Nodes (6): main(), seed(), live(), Product, Content, SectionProduct

### Community 72 - "rabbitmq"
Cohesion: 0.12
Nodes (17): source, target, RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, RABBITMQ_DEFAULT_VHOST, RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS, configs, cpus (+9 more)

### Community 82 - "main.py"
Cohesion: 0.18
Nodes (3): OriginGuard, healthz(), lifespan()

### Community 83 - "environment"
Cohesion: 0.41
Nodes (19): environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER, VSE_PO_99__RABBIT__PASSWORD (+11 more)

### Community 84 - "email.py"
Cohesion: 0.24
Nodes (5): EmailGateway, SentEmail, send_2fa(), send_confirmation(), send_password_reset()

### Community 86 - "store.py"
Cohesion: 0.14
Nodes (3): AuthConfig, SessionConfig, failures_key()

### Community 88 - "postgres"
Cohesion: 0.13
Nodes (15): POSTGRES_DB, POSTGRES_INITDB_ARGS, POSTGRES_PASSWORD, POSTGRES_USER, command, cpus, environment, image (+7 more)

### Community 91 - "ci-cd.yml"
Cohesion: 0.15
Nodes (11): env, UV_PYTHON, UV_PYTHON_PREFERENCE, UV_VERSION, name, deploy-ci.sh script, compose(), E2E_APP_IMAGE (+3 more)

### Community 92 - "jobs"
Cohesion: 0.14
Nodes (14): needs, runs-on, timeout-minutes, jobs, integration, notify, quality, if (+6 more)

### Community 94 - "email/__init__.py"
Cohesion: 0.15
Nodes (13): _params(), ResendClient, ResendConnectionError, AttachmentInput, AttachmentList, Email, EmailList, RetrievedAttachment (+5 more)

### Community 97 - "x-app"
Cohesion: 0.18
Nodes (10): name, networks, volumes, pgdata, rabbitmq-data, redis_data, x-app, build (+2 more)

### Community 98 - "PillowImageConverter"
Cohesion: 0.22
Nodes (4): PillowImageConverter, ImageConverterProvider, test_bounded_webp(), test_r2_upload_uses_size_signed_put()

### Community 99 - "TaskManager"
Cohesion: 0.11
Nodes (3): EmailNotVerifiedError, UserAlreadyExistsError, TaskManager

### Community 100 - "healthcheck"
Cohesion: 0.44
Nodes (11): healthcheck, healthcheck, interval, retries, start_interval, start_period, test, timeout (+3 more)

### Community 102 - "scheduler"
Cohesion: 0.11
Nodes (24): depends_on, grants, rabbitmq, redis, condition, condition, condition, build (+16 more)

### Community 109 - "migrator"
Cohesion: 0.15
Nodes (13): postgres, build, command, cpus, depends_on, image, init, logging (+5 more)

### Community 110 - "Base"
Cohesion: 0.34
Nodes (10): Address, Base, CartItem, CreatedAtMixin, UpdatedAtMixin, UuidPrimaryKeyMixin, Outbox, ProductComponent (+2 more)

### Community 111 - "deploy"
Cohesion: 0.18
Nodes (12): concurrency, cancel-in-progress, group, concurrency, environment, if, needs, runs-on (+4 more)

### Community 113 - "publish"
Cohesion: 0.15
Nodes (14): permissions, publish, image, permissions, attestations, contents, id-token, packages (+6 more)

### Community 119 - "cached_catalog.py"
Cohesion: 0.12
Nodes (13): ProductDetailsDto, ProductPageDto, ProductSearchDto, GetProductInteractor, ListProductsInteractor, ProductCatalogReader, CachedCatalogGateway, CatalogReadLocks (+5 more)

### Community 121 - "rabbitmq"
Cohesion: 0.25
Nodes (8): RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, environment, hostname, image, ports, volumes, rabbitmq

### Community 122 - "FailureResponse"
Cohesion: 0.29
Nodes (3): FailureResponse, InvalidFieldResponse, InvalidInputResponse

### Community 124 - "SessionDto"
Cohesion: 0.09
Nodes (7): LogoutAllExceptInteractor, LogoutAllInteractor, LogoutInteractor, SessionSigner, SessionStore, ensure_guest_cart_id(), read_guest_cart_id()

### Community 125 - "typing"
Cohesion: 0.08
Nodes (5): PostgresConfig, RabbitConfig, RedisConfig, S3Config, test_r2_public_domain()

### Community 126 - "test_one_challenge_creates_one_session_under_concurrent_redemption"
Cohesion: 0.20
Nodes (5): challenge_key(), digest(), EmailCodes, RedisLoginChallengeStore, token_key()

### Community 127 - "bucket"
Cohesion: 0.29
Nodes (7): command, depends_on, environment, image, volumes, S3_BUCKET, bucket

### Community 130 - "exception_handlers.py"
Cohesion: 0.18
Nodes (12): AccessDeniedError, RestaurantSettingsUnavailableError, conflict(), _handle_access_denied(), _handle_auth_error(), _handle_unexpected(), password_error(), register_exception_handlers() (+4 more)

### Community 131 - "routers/order.py"
Cohesion: 0.16
Nodes (21): CancelOrderDto, CompleteOrderDto, ConfirmOrderDto, EditOrderDto, OrderDto, OrderVersionDto, CancelOrderInteractor, ClaimOrderInteractor (+13 more)

### Community 133 - "LoggingConfig"
Cohesion: 0.18
Nodes (6): LoggingConfig, build_dict_config(), setup_logging(), test_every_success_has_explicit_contract(), test_no_owner_writes_or_public_user_directory(), test_no_raw_request_target_in_uvicorn_log()

### Community 134 - "redis"
Cohesion: 0.29
Nodes (7): REDISCLI_AUTH, command, environment, image, ports, volumes, redis

### Community 135 - "environment"
Cohesion: 0.29
Nodes (7): PGDATABASE, PGHOST, PGPASSWORD, PGUSER, VSE_PO_99_RUNTIME_PASSWORD, VSE_PO_99_RUNTIME_USER, environment

### Community 136 - "AppConfig"
Cohesion: 0.09
Nodes (10): AppConfig, ClientIPMiddleware, parse_ip(), get_ip(), get_user_agent(), _client(), test_boundary_configuration_rejects_broad_or_ambiguous_values(), test_configured_origins_are_normalized_and_deduplicated() (+2 more)

### Community 138 - "steps"
Cohesion: 0.38
Nodes (11): steps, steps, steps, steps, steps, steps, id, if (+3 more)

### Community 139 - "address"
Cohesion: 0.20
Nodes (4): address(), addresses(), remove_address(), AddressResponse

### Community 141 - "updates"
Cohesion: 0.20
Nodes (9): python, update-types, interval, updates, directory, groups, package-ecosystem, schedule (+1 more)

### Community 142 - "docker-compose.e2e.yml"
Cohesion: 0.40
Nodes (4): internal, networks, default, edge

### Community 143 - "test_relay_republishes_same_message_when_mark_sent_fails"
Cohesion: 0.28
Nodes (3): Relay, drain_outbox(), test_relay_republishes_same_message_when_mark_sent_fails()

### Community 144 - "backend-second"
Cohesion: 0.50
Nodes (4): image, networks, ports, backend-second

### Community 146 - "providers.py"
Cohesion: 0.10
Nodes (33): get_providers(), AccountGatewayProvider, AddressGatewayProvider, AddressInteractorProvider, AuthInteractorProvider, CartGatewayProvider, CartInteractorProvider, EmailChangeStoreProvider (+25 more)

### Community 149 - "UserCacheInvalidator"
Cohesion: 0.27
Nodes (3): UserCache, UserCacheInvalidator, UserCacheReader

### Community 151 - "image"
Cohesion: 0.33
Nodes (6): E2E_APP_IMAGE, env, needs, runs-on, timeout-minutes, image

### Community 152 - "uuid"
Cohesion: 0.15
Nodes (6): downgrade(), upgrade(), test_checkout_retry_preserves_new_basket_and_rejects_changed_body(), test_concurrent_checkout_consumes_one_basket(), test_public_slug_targets_vanish_when_expired_or_disabled(), wait_for_postgres_lock()

### Community 153 - "scheduler"
Cohesion: 0.40
Nodes (5): build, command, image, init, scheduler

### Community 154 - "QueueResponse"
Cohesion: 0.20
Nodes (6): DeliveryResponse, KitchenResponse, OperatorResponse, QueueOrderResponse, StaffOrderResponse, QueueResponse

### Community 160 - "deploy-vps.sh"
Cohesion: 0.83
Nodes (3): compose(), prune_release_images(), deploy-vps.sh script

### Community 163 - "json"
Cohesion: 0.39
Nodes (3): main(), dump_db_json(), _encode_decimal()

### Community 164 - "env.py"
Cohesion: 0.22
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 165 - "test_deployment.py"
Cohesion: 0.43
Nodes (5): test_dev_cannot_send_mail_or_touch_r2(), test_no_implicit_vps_credentials(), test_private_services_and_scheduler(), test_prod_has_one_uvicorn_worker_and_one_taskiq_worker(), test_runtime_cannot_use_migration_credentials()

### Community 166 - "SessionDto"
Cohesion: 0.22
Nodes (4): SessionDto, GetActiveSessionsInteractor, get_active_sessions(), SessionResponse

### Community 167 - "RuleError"
Cohesion: 0.07
Nodes (32): AuditEntryResponse, CourierCashResponse, OrderQueueRequest, ProductRevenueResponse, ReportPeriodRequest, RevenueGroupResponse, SalesReportResponse, StaffPaymentResponse (+24 more)

### Community 169 - "test_rate_limit_identity_and_sensitive_budgets"
Cohesion: 0.12
Nodes (6): RateLimiter, build_v1_router(), test_rate_limit_identity_and_sensitive_budgets(), identify(), test_rate_limits_use_full_route_templates(), test_role_routes_use_configured_prefixes()

### Community 171 - "on"
Cohesion: 0.25
Nodes (8): on, pull_request, push, workflow_dispatch, branches, paths-ignore, branches, paths-ignore

### Community 172 - "gateways/order.py"
Cohesion: 0.31
Nodes (5): fields(), AuditEntry, Order, OrderHistory, OrderItem

## Knowledge Gaps
- **24 isolated node(s):** `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT`, `VSE_PO_99__POSTGRES__HOST`, `VSE_PO_99__POSTGRES__USER` (+19 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 890 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Settings` connect `Settings` to `routers/product.py`, `storage/s3.py`, `validator.py`, `routers/auth.py`, `test_shop.py`, `httpx`, `.get_session`, `decimal`, `CacheConfig`, `routers/user.py`, `routers/events.py`, `gateways/product.py`, `email.py`, `store.py`, `PillowImageConverter`, `test_router.py`, `cached_catalog.py`, `SessionDto`, `typing`, `LoggingConfig`, `AppConfig`, `providers.py`, `ItsDangerousSessionSigner`, `UserCacheInvalidator`, `EventBus`, `test_rate_limit_identity_and_sensitive_budgets`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 40 inferred relationships involving `User` (e.g. with `ContactInfoDto` and `DeleteAddressInteractor`) actually correct?**
  _`User` has 40 INFERRED edges - model-reasoned connections that need verification._
- **What connects `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT` to the rest of the system?**
  _24 weakly-connected nodes found - possible missing edges._
- **Should `routers/account.py` be split into smaller, more focused modules?**
  _Cohesion score 0.053763440860215055 - nodes in this community are weakly interconnected._
- **Why does `User` connect `User` to `routers/account.py`, `TransactionManager`, `require`, `RestaurantSettings`, `UserUpdateDto`, `AccountDBGateway`, `User`, `interactors/auth.py`, `interactors/user.py`, `dto/order.py`, `Settings`, `routers/address.py`, `interactors/product.py`, `CacheConfig`, `routers/user.py`, `RestaurantGateway`, `cached_catalog.py`, `routers/order.py`, `UserCacheInvalidator`, `RedisUserCache`, `SessionDto`, `test_rate_limit_identity_and_sensitive_budgets`, `gateways/order.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `Settings` (e.g. with `AppConfig` and `AuthConfig`) actually correct?**
  _`Settings` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `TransactionManager` be split into smaller, more focused modules?**
  _Cohesion score 0.1254355400696864 - nodes in this community are weakly interconnected._