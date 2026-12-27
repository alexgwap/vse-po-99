# Graph Report - vse-po-99  (2026-12-28)

## Corpus Check
- 284 files · ~62,311 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 5, .example 3, .ini 1)

## Summary
- 2893 nodes · 8453 edges · 169 communities (115 shown, 54 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1031 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7dab7ee5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- routers/product.py
- dependencies/auth.py
- dataclasses
- routers/cart.py
- environment
- with
- Shop
- ReportDBGateway
- storage/s3.py
- options
- support/postgres.py
- dto/order.py
- require
- RestaurantSettings
- validator.py
- orders.py
- interactors/auth.py
- pg
- routers/auth.py
- env
- CacheConfig
- ReportGateway
- depends_on
- Role
- caddy
- rate_limiting/rate_limiter.py
- x-app
- .__call__
- services
- postgres
- CachedUserGateway
- RedisSessionStore
- test_shop.py
- environment
- redis_asyncio
- backend
- User
- backend
- migrator
- domain/conftest.py
- pydantic
- TransactionManager
- OrderStatus
- caddy
- services
- schemas/report.py
- schemas/common.py
- pg
- worker
- Settings
- integration.sh
- UserUpdateDto
- decimal
- AccountDBGateway
- redis
- interactors/product.py
- ProductDBGateway
- asyncio
- routers/user.py
- TaskiqTaskManager
- support/http.py
- grants
- queue
- fastapi
- proxy
- docker-compose.prod.yml
- dependencies/pagination.py
- vse-po-99
- rabbitmq
- RedisPhotoUploadStore
- main.py
- environment
- logging
- ProductCardDto
- postgres
- ci-cd.yml
- jobs
- httpx
- RequestIdTaskiqMiddleware
- x-app
- PillowImageConverter
- client_ip.py
- healthcheck
- scheduler
- ProductSearchDto
- migrator
- datetime
- deploy
- test_router.py
- publish
- ProductSearchDto
- rabbitmq
- routers/account.py
- typing
- SessionStore
- typing
- test_one_challenge_creates_one_session_under_concurrent_redemption
- bucket
- exception_handlers.py
- routers/order.py
- routers/events.py
- LoggingConfig
- redis
- grants
- AppConfig
- e2e.sh
- steps
- EmailGateway
- store.py
- updates
- docker-compose.e2e.yml
- pytest
- backend-second
- RedisEmailLinkTokenStore
- providers.py
- SessionConfig
- RedisUserCache
- test_rate_limit_identity_and_sensitive_budgets
- grants
- image
- env.py
- scheduler
- Relay
- SessionDto
- logging/middleware.py
- RedisProductCache
- email/__init__.py
- deploy-vps.sh
- json
- ReportPeriodDto
- test_deployment.py
- AccessResponse
- test_rule_errors.py
- json_formatter.py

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
- `test_every_rule_code_has_an_http_status()` --uses--> `RuleCode`  [INFERRED]
  tests/service/controllers/api/rest/v1/test_rule_errors.py → src/vse_po_99/domain/errors.py
- `CheckoutFactory` --uses--> `CreateOrderDto`  [INFERRED]
  tests/support/orders.py → src/vse_po_99/application/dto/order.py
- `Shop` --uses--> `CreateOrderDto`  [INFERRED]
  tests/support/orders.py → src/vse_po_99/application/dto/order.py
- `test_two_commands_with_same_version_serialize()` --uses--> `PhoneOrderDto`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/application/dto/order.py
- `test_two_commands_with_same_version_serialize()` --uses--> `FulfillmentMethod`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/domain/order.py

## Import Cycles
- None detected.

## Communities (169 total, 54 thin omitted)

### Community 0 - "routers/product.py"
Cohesion: 0.18
Nodes (11): GetProductInteractor, availability(), catalog(), create_product(), edit_product(), full_menu(), product(), replace_photo() (+3 more)

### Community 1 - "dependencies/auth.py"
Cohesion: 0.24
Nodes (6): AuthenticateInteractor, get_optional_user(), get_session_token(), get_user(), identify_session(), require_user()

### Community 2 - "dataclasses"
Cohesion: 0.19
Nodes (9): CustomerOrderDto, StaffOrderDto, OrderMessage, FulfillmentMethod, OrderAction, validate_checkout(), PaymentMethod, OrderDBMapper (+1 more)

### Community 3 - "routers/cart.py"
Cohesion: 0.06
Nodes (30): CartDto, CartItemDto, FavoriteDto, FavoritesDto, RepeatOrderDto, GetCartInteractor, GetFavoritesInteractor, MergeCartInteractor (+22 more)

### Community 4 - "environment"
Cohesion: 0.21
Nodes (35): environment, VSE_PO_99__APP__ADMIN_API_PREFIX, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__CORS_EXTRA_ORIGINS, VSE_PO_99__APP__STAFF_API_PREFIX, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__LOG__JSON_LOGS (+27 more)

### Community 5 - "with"
Cohesion: 0.08
Nodes (25): with, cache-dependency-glob, cache-from, cache-to, compression-level, context, create-storage-record, enable-cache (+17 more)

### Community 8 - "storage/s3.py"
Cohesion: 0.06
Nodes (16): ObjectMeta, PresignedUpload, ObjectReader, ObjectRemover, ObjectWriter, PublicUrlBuilder, StorageUnavailableError, UploadUrlIssuer (+8 more)

### Community 9 - "options"
Cohesion: 0.22
Nodes (16): logging, logging, logging, driver, options, logging, max-file, max-size (+8 more)

### Community 10 - "support/postgres.py"
Cohesion: 0.13
Nodes (6): pg_sessions(), postgres_cluster(), postgres_database(), PostgresCluster, redis_client(), redis_socket()

### Community 11 - "dto/order.py"
Cohesion: 0.13
Nodes (12): CreateOrderDto, OrderItemDto, OrderQuoteDto, PhoneOrderDto, found(), CreateOrderInteractor, _subtotal(), OrderGateway (+4 more)

### Community 12 - "require"
Cohesion: 0.23
Nodes (6): require(), RuleCode, has_other_active_admin(), lock_admin_access(), lock_existing_account(), UserDBMapper

### Community 13 - "RestaurantSettings"
Cohesion: 0.06
Nodes (33): ContentDto, HomeDto, RestaurantSettingsDto, SaveContentDto, RestaurantSettingsUnavailableError, GetHomeInteractor, GetPublicContentInteractor, SaveContentInteractor (+25 more)

### Community 14 - "validator.py"
Cohesion: 0.13
Nodes (7): PasswordPolicyError, PasswordConfig, Argon2PasswordHasher, _verify(), _context_tokens(), SimplePasswordValidator, test_password_rule_diagnostics()

### Community 15 - "orders.py"
Cohesion: 0.11
Nodes (14): Order, test_checkout_retry_preserves_new_basket_and_rejects_changed_body(), test_concurrent_checkout_consumes_one_basket(), test_response_lost_after_commit_is_recoverable_without_duplicate_event(), after_commit(), test_revocation_denies_new_request_while_authenticated_claim_finishes(), claim(), test_two_commands_with_same_version_serialize() (+6 more)

### Community 16 - "interactors/auth.py"
Cohesion: 0.10
Nodes (15): AccessDeniedError, AuthError, EmailNotVerifiedError, InvalidCredentialsError, InvalidResetTokenError, InvalidTwoFactorCodeError, InvalidVerificationTokenError, LoginChallengeExpiredError (+7 more)

### Community 17 - "pg"
Cohesion: 0.10
Nodes (26): POSTGRES_DB, POSTGRES_PASSWORD, REDISCLI_AUTH, TZ, interval, retries, test, command (+18 more)

### Community 18 - "routers/auth.py"
Cohesion: 0.07
Nodes (26): LogoutAllExceptInteractor, LogoutInteractor, RequestPasswordResetInteractor, change_password(), check_verification_token(), get_active_sessions(), login(), logout() (+18 more)

### Community 19 - "env"
Cohesion: 0.11
Nodes (19): API_HOST, APP_IMAGE, FRONTEND_ORIGIN, GH_TOKEN, GHCR_TOKEN, PROD_ENV, R2_BUCKET, R2_ENDPOINT (+11 more)

### Community 20 - "CacheConfig"
Cohesion: 0.22
Nodes (3): CacheConfig, catalog_generation_key(), test_cache_prefixes_are_namespaced_strings()

### Community 21 - "ReportGateway"
Cohesion: 0.18
Nodes (7): AuditEntryDto, OrderQueueDto, OrderQueuePageDto, GetOrderHistoryInteractor, GetOrderQueueInteractor, ListAuditEntriesInteractor, ReportGateway

### Community 22 - "depends_on"
Cohesion: 0.30
Nodes (12): depends_on, condition, bucket, migrator, rabbitmq, redis, condition, condition (+4 more)

### Community 23 - "Role"
Cohesion: 0.23
Nodes (4): Role, available_actions(), Order, OrderChanged

### Community 24 - "caddy"
Cohesion: 0.08
Nodes (26): condition, create_host_path, cap_drop, command, cpus, depends_on, env_file, environment (+18 more)

### Community 25 - "rate_limiting/rate_limiter.py"
Cohesion: 0.18
Nodes (6): RedisRateLimiter, clock(), test_concurrent_same_timestamp_consumes_exact_budget(), test_idle_key_expires_and_new_request_is_allowed(), test_ip_and_endpoint_have_separate_budget(), test_window_excludes_exact_left_boundary()

### Community 26 - "x-app"
Cohesion: 0.13
Nodes (15): x-app, build, cap_drop, x-app-image, build, image, init, pull_policy (+7 more)

### Community 28 - "services"
Cohesion: 0.08
Nodes (24): command, depends_on, image, volumes, depends_on, image, networks, ports (+16 more)

### Community 29 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, ports, volumes, postgres

### Community 30 - "CachedUserGateway"
Cohesion: 0.16
Nodes (3): UserCreateDto, UserCacheReader, CachedUserGateway

### Community 31 - "RedisSessionStore"
Cohesion: 0.25
Nodes (5): _build_session_key(), _build_user_key(), _hash(), RedisSessionStore, _session_key_prefix()

### Community 32 - "test_shop.py"
Cohesion: 0.06
Nodes (44): get_settings(), receive(), Signals, test_delayed_photo_job_keeps_newer_published_photo(), publish(), shop(), login(), test_admin_edits_account_profile() (+36 more)

### Community 33 - "environment"
Cohesion: 0.42
Nodes (22): environment, environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__HOST, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER (+14 more)

### Community 34 - "redis_asyncio"
Cohesion: 0.23
Nodes (3): SessionSigner, ensure_guest_cart_id(), read_guest_cart_id()

### Community 35 - "backend"
Cohesion: 0.13
Nodes (15): build, cap_drop, command, cpus, image, init, mem_limit, pull_policy (+7 more)

### Community 36 - "User"
Cohesion: 0.33
Nodes (3): GetActiveSessionsInteractor, GetOrderCountsInteractor, User

### Community 37 - "backend"
Cohesion: 0.57
Nodes (8): healthcheck, interval, retries, test, timeout, healthcheck, healthcheck, healthcheck

### Community 38 - "migrator"
Cohesion: 0.25
Nodes (8): postgres, build, command, depends_on, image, init, condition, migrator

### Community 39 - "domain/conftest.py"
Cohesion: 0.23
Nodes (3): OrderFactory, ProductFactory, UserFactory

### Community 40 - "pydantic"
Cohesion: 0.12
Nodes (10): CartItemResponse, AvailabilityResponse, BundleRefResponse, CatalogPageResponse, PhotoResponse, ProductCardResponse, ProductResponse, StaffPageResponse (+2 more)

### Community 41 - "TransactionManager"
Cohesion: 0.10
Nodes (13): ListUsersInteractor, EmailChangeStore, LoginChallengeStore, PasswordResetTokenStore, TransactionManager, UserCache, UserCacheInvalidator, CredentialReader (+5 more)

### Community 42 - "OrderStatus"
Cohesion: 0.11
Nodes (20): RuleError, OrderStatus, fixed_order_time(), test_confirm_receiving_choice(), test_expired_preorder_requires_explicit_choice(), test_insufficient_cash_leaves_order_pending(), test_invalid_tariff_does_not_confirm(), test_night_and_exception() (+12 more)

### Community 43 - "caddy"
Cohesion: 0.14
Nodes (14): condition, depends_on, image, networks, ports, volumes, ip_range, subnet (+6 more)

### Community 44 - "services"
Cohesion: 0.12
Nodes (17): build, image, init, networks, ports, S3_IGNORE_SUBDOMAIN_BUCKETNAME, environment, image (+9 more)

### Community 45 - "schemas/report.py"
Cohesion: 0.12
Nodes (12): DeliveryResponse, KitchenResponse, OperatorResponse, OrderSummaryResponse, QueueOrderResponse, AuditEntryResponse, CourierCashResponse, OrderHistoryResponse (+4 more)

### Community 46 - "schemas/common.py"
Cohesion: 0.10
Nodes (12): ChangeAccessRequest, PreferencesSchema, UpdateAccountProfileRequest, UpdateContactRequest, VerifyEmailRequest, AddressRequest, SaveAddressRequest, FailureResponse (+4 more)

### Community 47 - "pg"
Cohesion: 0.20
Nodes (19): depends_on, image, depends_on, condition, bucket, grants, pg, rabbit (+11 more)

### Community 48 - "worker"
Cohesion: 0.13
Nodes (15): worker, build, cap_drop, command, cpus, image, init, mem_limit (+7 more)

### Community 50 - "integration.sh"
Cohesion: 0.09
Nodes (22): PATH, integration.sh script, VSE_PO_99__APP__RATE_LIMIT_ENABLED, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__HOST, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER, VSE_PO_99__RABBIT__HOST (+14 more)

### Community 51 - "UserUpdateDto"
Cohesion: 0.11
Nodes (6): UserUpdateDto, UserNotFoundError, ChangePasswordInteractor, ResetPasswordInteractor, VerifyEmailInteractor, UpdateUserProfileInteractor

### Community 52 - "decimal"
Cohesion: 0.10
Nodes (12): ProductCache, ProductCacheInvalidator, ProductCacheReader, ProductReader, Product, ProductComponent, ProductKind, ProductCacheSchema (+4 more)

### Community 53 - "AccountDBGateway"
Cohesion: 0.06
Nodes (20): AccountDto, AddressDto, SaveAddressDto, SavedAddressDto, DeleteAddressInteractor, ListAddressesInteractor, SaveAddressInteractor, AddressGateway (+12 more)

### Community 54 - "redis"
Cohesion: 0.20
Nodes (10): REDISCLI_AUTH, command, cpus, environment, image, mem_limit, restart, stop_grace_period (+2 more)

### Community 55 - "interactors/product.py"
Cohesion: 0.13
Nodes (14): AvailabilityDto, PhotoKeyDto, ProductAvailabilityDto, ProductCreateDto, ProductUpdateDto, ReplacePhotoDto, CreateProductInteractor, ProcessMenuPhotoInteractor (+6 more)

### Community 57 - "asyncio"
Cohesion: 0.17
Nodes (18): test_email_change_and_password_reset_revoke_existing_sessions(), bootstrap_admin(), check_outbox_recovery(), check_photo_retry(), retries_announced(), compose(), outbox_counts(), paused_service() (+10 more)

### Community 58 - "routers/user.py"
Cohesion: 0.13
Nodes (8): DeleteUserAccountInteractor, GetUserProfileInteractor, delete_me(), get_me(), update_me(), UserProfileResponse, UserProfileUpdateRequest, test_delete_account_cleans_session_data_only_after_commit()

### Community 60 - "support/http.py"
Cohesion: 0.32
Nodes (3): app(), photo_server(), PhotoUpload

### Community 61 - "grants"
Cohesion: 0.12
Nodes (17): migrator, PGPASSWORD, S3_IGNORE_SUBDOMAIN_BUCKETNAME, TZ, VSE_PO_99_RUNTIME_PASSWORD, command, depends_on, environment (+9 more)

### Community 62 - "queue"
Cohesion: 0.24
Nodes (8): audit(), counts(), history(), queue(), report(), OrderQueueRequest, ReportPeriodRequest, SalesReportResponse

### Community 63 - "fastapi"
Cohesion: 0.13
Nodes (5): RateLimiter, RateLimiterUnavailableError, default_budget(), limit_api_route(), route_template()

### Community 64 - "proxy"
Cohesion: 0.15
Nodes (17): networks, networks, ip_range, subnet, internal, gw_priority, gw_priority, config (+9 more)

### Community 65 - "docker-compose.prod.yml"
Cohesion: 0.11
Nodes (18): configs, rabbitmq, name, content, services, volumes, cache, pgdata (+10 more)

### Community 72 - "rabbitmq"
Cohesion: 0.12
Nodes (16): source, target, RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, RABBITMQ_DEFAULT_VHOST, RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS, configs, cpus (+8 more)

### Community 82 - "main.py"
Cohesion: 0.14
Nodes (5): EventBus, healthz(), lifespan(), test_delete_own_account_over_http(), redis()

### Community 83 - "environment"
Cohesion: 0.41
Nodes (19): environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER, VSE_PO_99__RABBIT__PASSWORD (+11 more)

### Community 84 - "logging"
Cohesion: 0.17
Nodes (3): UtcFormatter, process_photo(), close_container()

### Community 86 - "ProductCardDto"
Cohesion: 0.13
Nodes (6): ProductCardDto, ImageConverter, ProductGateway, ProductSaver, ProductUpdater, UUIDGenerator

### Community 88 - "postgres"
Cohesion: 0.14
Nodes (14): POSTGRES_DB, POSTGRES_INITDB_ARGS, POSTGRES_PASSWORD, POSTGRES_USER, command, cpus, environment, image (+6 more)

### Community 91 - "ci-cd.yml"
Cohesion: 0.14
Nodes (12): env, UV_PYTHON, UV_PYTHON_PREFERENCE, UV_VERSION, name, on, pull_request, push (+4 more)

### Community 92 - "jobs"
Cohesion: 0.14
Nodes (14): needs, runs-on, timeout-minutes, jobs, integration, notify, quality, if (+6 more)

### Community 94 - "httpx"
Cohesion: 0.10
Nodes (13): _params(), ResendClient, RedisMailbox, AttachmentInput, AttachmentList, Email, EmailList, RetrievedAttachment (+5 more)

### Community 97 - "x-app"
Cohesion: 0.18
Nodes (10): name, networks, volumes, pgdata, rabbitmq-data, redis_data, x-app, build (+2 more)

### Community 99 - "client_ip.py"
Cohesion: 0.21
Nodes (4): ClientIPMiddleware, parse_ip(), get_ip(), get_user_agent()

### Community 100 - "healthcheck"
Cohesion: 0.44
Nodes (11): healthcheck, healthcheck, interval, retries, start_interval, start_period, test, timeout (+3 more)

### Community 102 - "scheduler"
Cohesion: 0.14
Nodes (14): build, cap_drop, command, cpus, image, init, mem_limit, pull_policy (+6 more)

### Community 105 - "ProductSearchDto"
Cohesion: 0.21
Nodes (6): ProductDetailsDto, ProductPageDto, ProductSearchDto, ListProductsInteractor, ProductCatalogReader, ProductSearchRequest

### Community 109 - "migrator"
Cohesion: 0.17
Nodes (12): postgres, build, command, cpus, depends_on, image, init, mem_limit (+4 more)

### Community 110 - "datetime"
Cohesion: 0.15
Nodes (20): live(), visible(), Address, AuditEntry, Base, CartItem, CreatedAtMixin, UpdatedAtMixin (+12 more)

### Community 111 - "deploy"
Cohesion: 0.18
Nodes (12): concurrency, cancel-in-progress, group, concurrency, environment, if, needs, runs-on (+4 more)

### Community 112 - "test_router.py"
Cohesion: 0.08
Nodes (3): test_logout_commands_revoke_only_intended_sessions(), test_documented_request_examples_parse(), test_rate_limits_use_full_route_templates()

### Community 113 - "publish"
Cohesion: 0.15
Nodes (14): permissions, publish, image, permissions, attestations, contents, id-token, packages (+6 more)

### Community 119 - "ProductSearchDto"
Cohesion: 0.18
Nodes (7): CachedCatalogGateway, CatalogReadLocks, test_catalog_cache_generation_and_public_private_separation(), catalog(), test_catalog_reads_postgres_when_redis_connection_is_unavailable(), test_catalog_returns_sql_result_when_redis_rejects_cache_fill(), LocalMenuURLs

### Community 121 - "rabbitmq"
Cohesion: 0.25
Nodes (8): RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, environment, hostname, image, ports, volumes, rabbitmq

### Community 122 - "routers/account.py"
Cohesion: 0.09
Nodes (29): AccessDto, AccountProfileUpdateDto, ChangeAccessDto, ChangeEmailDto, ContactDto, ContactInfoDto, PreferencesDto, VerifyEmailDto (+21 more)

### Community 123 - "typing"
Cohesion: 0.13
Nodes (3): PasswordHasher, PasswordValidator, TaskManager

### Community 125 - "typing"
Cohesion: 0.11
Nodes (3): PostgresConfig, RabbitConfig, RedisConfig

### Community 126 - "test_one_challenge_creates_one_session_under_concurrent_redemption"
Cohesion: 0.18
Nodes (6): challenge_key(), digest(), EmailCodes, RedisLoginChallengeStore, token_key(), test_one_challenge_creates_one_session_under_concurrent_redemption()

### Community 127 - "bucket"
Cohesion: 0.29
Nodes (7): command, depends_on, environment, image, volumes, S3_BUCKET, bucket

### Community 130 - "exception_handlers.py"
Cohesion: 0.33
Nodes (9): conflict(), _handle_access_denied(), _handle_auth_error(), _handle_unexpected(), password_error(), register_exception_handlers(), restaurant_settings_unavailable(), rule_error() (+1 more)

### Community 131 - "routers/order.py"
Cohesion: 0.05
Nodes (59): CancelOrderDto, CompleteOrderDto, ConfirmOrderDto, EditOrderDto, OrderDto, OrderVersionDto, CancelOrderInteractor, ClaimOrderInteractor (+51 more)

### Community 132 - "routers/events.py"
Cohesion: 0.19
Nodes (5): OriginGuard, check(), load_counts(), updates(), stream()

### Community 133 - "LoggingConfig"
Cohesion: 0.26
Nodes (4): LoggingConfig, build_dict_config(), setup_logging(), test_no_raw_request_target_in_uvicorn_log()

### Community 134 - "redis"
Cohesion: 0.29
Nodes (7): REDISCLI_AUTH, command, environment, image, ports, volumes, redis

### Community 135 - "grants"
Cohesion: 0.12
Nodes (17): migrator, PGDATABASE, PGHOST, PGPASSWORD, PGUSER, VSE_PO_99_RUNTIME_PASSWORD, VSE_PO_99_RUNTIME_USER, command (+9 more)

### Community 136 - "AppConfig"
Cohesion: 0.12
Nodes (6): AppConfig, _client(), test_boundary_configuration_rejects_broad_or_ambiguous_values(), test_configured_origins_are_normalized_and_deduplicated(), test_forwarded_chain(), test_single_address_headers_require_one_valid_address_from_a_trusted_peer()

### Community 137 - "e2e.sh"
Cohesion: 0.40
Nodes (5): compose(), E2E_APP_IMAGE, e2e.sh script, TEST_REDIS_PASSWORD, VSE99_E2E_PROJECT

### Community 138 - "steps"
Cohesion: 0.38
Nodes (11): steps, steps, steps, steps, steps, steps, id, if (+3 more)

### Community 139 - "EmailGateway"
Cohesion: 0.29
Nodes (5): EmailGateway, SentEmail, send_2fa(), send_confirmation(), send_password_reset()

### Community 141 - "updates"
Cohesion: 0.20
Nodes (9): python, update-types, interval, updates, directory, groups, package-ecosystem, schedule (+1 more)

### Community 142 - "docker-compose.e2e.yml"
Cohesion: 0.40
Nodes (4): internal, networks, default, edge

### Community 143 - "pytest"
Cohesion: 0.10
Nodes (8): test_recipe_check_guards_commit_and_preserves_previous_recipe(), test_runtime_permissions_and_owner_history_guards(), test_reissued_link_revokes_predecessor_and_consumes_only_once(), test_public_slug_targets_vanish_when_expired_or_disabled(), test_relay_republishes_same_message_when_mark_sent_fails(), test_product_rejects_invalid_catalog_state(), test_recipe_requires_positive_portions(), test_relationship_requires_explicit_loading()

### Community 144 - "backend-second"
Cohesion: 0.50
Nodes (4): image, networks, ports, backend-second

### Community 146 - "providers.py"
Cohesion: 0.16
Nodes (39): get_providers(), AccountGatewayProvider, AddressGatewayProvider, AddressInteractorProvider, AuthInteractorProvider, CartGatewayProvider, CartInteractorProvider, DBProvider (+31 more)

### Community 148 - "RedisUserCache"
Cohesion: 0.33
Nodes (3): UserCacheSchema, RedisUserCache, test_late_profile_fill_cannot_overwrite_current_generation()

### Community 149 - "test_rate_limit_identity_and_sensitive_budgets"
Cohesion: 0.20
Nodes (4): build_v1_router(), test_rate_limit_identity_and_sensitive_budgets(), identify(), test_role_routes_use_configured_prefixes()

### Community 150 - "grants"
Cohesion: 0.33
Nodes (10): depends_on, grants, rabbitmq, redis, condition, condition, condition, depends_on (+2 more)

### Community 151 - "image"
Cohesion: 0.33
Nodes (6): E2E_APP_IMAGE, env, needs, runs-on, timeout-minutes, image

### Community 152 - "env.py"
Cohesion: 0.15
Nodes (6): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), downgrade(), upgrade()

### Community 153 - "scheduler"
Cohesion: 0.40
Nodes (5): build, command, image, init, scheduler

### Community 155 - "SessionDto"
Cohesion: 0.33
Nodes (3): SessionDto, SessionMapper, SessionData

### Community 156 - "logging/middleware.py"
Cohesion: 0.24
Nodes (4): get_request_id(), RequestIdFilter, reset_request_id(), set_request_id()

### Community 159 - "email/__init__.py"
Cohesion: 0.10
Nodes (13): ResendConfig, api_error_from_response(), ResendAPIError, ResendConnectionError, ResendError, ResendWebhookVerificationError, build_email_http_client(), ResendEvent (+5 more)

### Community 163 - "json"
Cohesion: 0.39
Nodes (3): main(), dump_db_json(), _encode_decimal()

### Community 164 - "ReportPeriodDto"
Cohesion: 0.46
Nodes (4): ReportPeriodDto, SalesReportDto, GetSalesReportInteractor, period()

### Community 165 - "test_deployment.py"
Cohesion: 0.43
Nodes (5): test_dev_cannot_send_mail_or_touch_r2(), test_no_implicit_vps_credentials(), test_private_services_and_scheduler(), test_prod_has_one_uvicorn_worker_and_one_taskiq_worker(), test_runtime_cannot_use_migration_credentials()

### Community 166 - "AccessResponse"
Cohesion: 0.29
Nodes (3): AccessResponse, AccountResponse, ContactInfoResponse

### Community 167 - "test_rule_errors.py"
Cohesion: 0.29
Nodes (3): test_api_returns_the_public_rule_code(), reject(), test_every_rule_code_has_an_http_status()

## Knowledge Gaps
- **24 isolated node(s):** `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT`, `PATH`, `VSE_PO_99__APP__RATE_LIMIT_ENABLED` (+19 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 886 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `routers/product.py`, `dependencies/auth.py`, `dataclasses`, `routers/cart.py`, `dto/order.py`, `require`, `RestaurantSettings`, `interactors/auth.py`, `CacheConfig`, `ReportGateway`, `Role`, `CachedUserGateway`, `TransactionManager`, `UserUpdateDto`, `AccountDBGateway`, `interactors/product.py`, `routers/user.py`, `ProductCardDto`, `ProductSearchDto`, `routers/account.py`, `routers/order.py`, `RedisUserCache`, `test_rate_limit_identity_and_sensitive_budgets`, `ReportPeriodDto`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Are the 40 inferred relationships involving `User` (e.g. with `ContactInfoDto` and `DeleteAddressInteractor`) actually correct?**
  _`User` has 40 INFERRED edges - model-reasoned connections that need verification._
- **What connects `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT` to the rest of the system?**
  _24 weakly-connected nodes found - possible missing edges._
- **Should `routers/cart.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05823293172690763 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `Settings` to `routers/product.py`, `dependencies/auth.py`, `storage/s3.py`, `validator.py`, `routers/auth.py`, `CacheConfig`, `test_shop.py`, `redis_asyncio`, `interactors/product.py`, `routers/user.py`, `fastapi`, `logging`, `test_router.py`, `ProductSearchDto`, `typing`, `routers/events.py`, `LoggingConfig`, `AppConfig`, `EmailGateway`, `store.py`, `providers.py`, `SessionConfig`, `test_rate_limit_identity_and_sensitive_budgets`, `email/__init__.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `Settings` (e.g. with `AppConfig` and `AuthConfig`) actually correct?**
  _`Settings` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `with` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._