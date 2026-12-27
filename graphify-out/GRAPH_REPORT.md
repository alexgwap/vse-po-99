# Graph Report - vse-po-99  (2026-12-28)

## Corpus Check
- 285 files · ~62,827 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 5, .example 3, .ini 1)

## Summary
- 2900 nodes · 8438 edges · 166 communities (112 shown, 54 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 1005 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bd446173`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- routers/product.py
- providers.py
- FulfillmentMethod
- routers/cart.py
- environment
- with
- test_delete_scrubs_account_and_retains_order_history
- asyncio
- storage/s3.py
- options
- support/postgres.py
- dto/order.py
- gateways/account.py
- RestaurantSettings
- validator.py
- orders.py
- interactors/auth.py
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
- .__call__
- services
- postgres
- interactors/auth.py
- RedisSessionStore
- test_shop.py
- environment
- redis_asyncio
- backend
- Signals
- backend
- migrator
- httpx
- pydantic
- TransactionManager
- pytest
- caddy
- services
- v1/schemas/order.py
- FailureResponse
- pg
- worker
- .get_session
- integration.sh
- decimal
- AccountDBGateway
- redis
- interactors/product.py
- mappers/product.py
- web.py
- routers/user.py
- TaskiqTaskManager
- support/http.py
- grants
- .__call__
- typing
- proxy
- get_settings
- test_settings_read_falls_back_and_failed_invalidation_rolls_back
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
- S3Config
- EmailVerificationTokenStore
- healthcheck
- scheduler
- ProductSearchDto
- migrator
- datetime
- deploy
- test_router.py
- publish
- ProductDBGateway
- rabbitmq
- routers/account.py
- interfaces/__init__.py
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
- e2e.sh
- steps
- EmailGateway
- RedisMailbox
- updates
- docker-compose.e2e.yml
- EventBus
- backend-second
- RedisEmailLinkTokenStore
- providers.py
- SessionConfig
- test_photo.py
- fixed_order_time
- test_delayed_photo_job_keeps_newer_published_photo
- image
- env.py
- scheduler
- Relay
- SessionDto
- RequestIdFilter
- email/__init__.py
- deploy-vps.sh
- json
- test_deployment.py
- require
- json_formatter.py

## God Nodes (most connected - your core abstractions)
1. `User` - 122 edges
2. `Settings` - 61 edges
3. `Role` - 57 edges
4. `RuleError` - 57 edges
5. `require()` - 56 edges
6. `get_providers()` - 48 edges
7. `TransactionManager` - 44 edges
8. `OrderDto` - 40 edges
9. `Order` - 38 edges
10. `RuleCode` - 32 edges

## Surprising Connections (you probably didn't know these)
- `test_catalog_cache_generation_and_public_private_separation()` --uses--> `ProductSearchDto`  [INFERRED]
  tests/integration/infrastructure/gateways/test_cached_catalog.py → src/vse_po_99/application/dto/product.py
- `test_catalog_reads_postgres_when_redis_connection_is_unavailable()` --uses--> `ProductSearchDto`  [INFERRED]
  tests/integration/infrastructure/gateways/test_cached_catalog.py → src/vse_po_99/application/dto/product.py
- `test_catalog_returns_sql_result_when_redis_rejects_cache_fill()` --uses--> `ProductSearchDto`  [INFERRED]
  tests/integration/infrastructure/gateways/test_cached_catalog.py → src/vse_po_99/application/dto/product.py
- `test_two_commands_with_same_version_serialize()` --uses--> `CartItemDto`  [INFERRED]
  tests/integration/application/interactors/test_order.py → src/vse_po_99/application/dto/cart.py
- `CheckoutFactory` --uses--> `CreateOrderDto`  [INFERRED]
  tests/support/orders.py → src/vse_po_99/application/dto/order.py

## Import Cycles
- 2-file cycle: `src/vse_po_99/infrastructure/email/__init__.py -> src/vse_po_99/infrastructure/email/client.py -> src/vse_po_99/infrastructure/email/__init__.py`

## Communities (166 total, 54 thin omitted)

### Community 0 - "routers/product.py"
Cohesion: 0.15
Nodes (11): availability(), catalog(), create_product(), edit_product(), full_menu(), product(), replace_photo(), staff_product() (+3 more)

### Community 1 - "providers.py"
Cohesion: 0.15
Nodes (14): AccessDto, ContactDto, ContactInfoDto, PreferencesDto, ChangeAccessInteractor, ConfirmEmailChangeInteractor, GetContactInteractor, GetPreferencesInteractor (+6 more)

### Community 2 - "FulfillmentMethod"
Cohesion: 0.12
Nodes (16): CustomerOrderDto, StaffOrderDto, OrderMessage, OrderQueueRequest, available_actions(), FulfillmentMethod, OrderAction, OrderStatus (+8 more)

### Community 3 - "routers/cart.py"
Cohesion: 0.07
Nodes (24): CartDto, FavoriteDto, FavoritesDto, RepeatOrderDto, GetCartInteractor, GetFavoritesInteractor, MergeCartInteractor, RepeatOrderInteractor (+16 more)

### Community 4 - "environment"
Cohesion: 0.21
Nodes (35): environment, VSE_PO_99__APP__ADMIN_API_PREFIX, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__CORS_EXTRA_ORIGINS, VSE_PO_99__APP__STAFF_API_PREFIX, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__LOG__JSON_LOGS (+27 more)

### Community 5 - "with"
Cohesion: 0.08
Nodes (25): with, cache-dependency-glob, cache-from, cache-to, compression-level, context, create-storage-record, enable-cache (+17 more)

### Community 6 - "test_delete_scrubs_account_and_retains_order_history"
Cohesion: 0.14
Nodes (7): UserDBGateway, test_concurrent_checkout_consumes_one_basket(), test_waiting_admin_rechecks_access_before_mutation(), test_delete_scrubs_account_and_retains_order_history(), test_last_active_admin_cannot_delete_account(), test_waiting_writes_cannot_restore_removed_account_data(), wait_for_postgres_lock()

### Community 7 - "asyncio"
Cohesion: 0.20
Nodes (12): bootstrap_admin(), check_outbox_recovery(), check_photo_retry(), retries_announced(), compose(), outbox_counts(), paused_service(), postgres_query() (+4 more)

### Community 8 - "storage/s3.py"
Cohesion: 0.11
Nodes (11): ObjectMeta, PresignedUpload, ObjectReader, ObjectRemover, ObjectWriter, PublicUrlBuilder, StorageUnavailableError, UploadUrlIssuer (+3 more)

### Community 9 - "options"
Cohesion: 0.09
Nodes (28): logging, logging, migrator, command, cpus, depends_on, image, logging (+20 more)

### Community 10 - "support/postgres.py"
Cohesion: 0.16
Nodes (4): pg_sessions(), postgres_cluster(), postgres_database(), PostgresCluster

### Community 11 - "dto/order.py"
Cohesion: 0.14
Nodes (11): CartItemDto, CreateOrderDto, OrderItemDto, OrderQuoteDto, PhoneOrderDto, found(), CreateOrderInteractor, _subtotal() (+3 more)

### Community 12 - "gateways/account.py"
Cohesion: 0.33
Nodes (6): has_other_active_admin(), lock_admin_access(), lock_existing_account(), UserDBMapper, User, pg_shop()

### Community 13 - "RestaurantSettings"
Cohesion: 0.07
Nodes (25): ContentDto, SaveContentDto, GetHomeInteractor, GetPublicContentInteractor, SaveContentInteractor, RestaurantGateway, configure(), get_content() (+17 more)

### Community 14 - "validator.py"
Cohesion: 0.13
Nodes (7): PasswordPolicyError, PasswordConfig, Argon2PasswordHasher, _verify(), _context_tokens(), SimplePasswordValidator, test_password_rule_diagnostics()

### Community 15 - "orders.py"
Cohesion: 0.09
Nodes (10): test_checkout_retry_preserves_new_basket_and_rejects_changed_body(), test_response_lost_after_commit_is_recoverable_without_duplicate_event(), after_commit(), test_two_commands_with_same_version_serialize(), CheckoutFactory, delivery_address(), VersionFactory, OrderFactory (+2 more)

### Community 16 - "interactors/auth.py"
Cohesion: 0.09
Nodes (15): AccessDeniedError, AuthError, EmailNotVerifiedError, InvalidCredentialsError, InvalidResetTokenError, InvalidVerificationTokenError, LoginChallengeExpiredError, SamePasswordError (+7 more)

### Community 17 - "pg"
Cohesion: 0.10
Nodes (26): POSTGRES_DB, POSTGRES_PASSWORD, REDISCLI_AUTH, TZ, interval, retries, test, command (+18 more)

### Community 18 - "routers/auth.py"
Cohesion: 0.09
Nodes (24): RegisterInteractor, change_password(), check_verification_token(), get_active_sessions(), login(), logout(), logout_all(), logout_others() (+16 more)

### Community 19 - "env"
Cohesion: 0.11
Nodes (19): API_HOST, APP_IMAGE, FRONTEND_ORIGIN, GH_TOKEN, GHCR_TOKEN, PROD_ENV, R2_BUCKET, R2_ENDPOINT (+11 more)

### Community 20 - "AccountDBGateway"
Cohesion: 0.18
Nodes (4): AccountDto, AccountProfileUpdateDto, AccountDBGateway, change_as_peer()

### Community 21 - "User"
Cohesion: 0.06
Nodes (24): AuditEntryDto, OrderQueueDto, OrderQueuePageDto, ReportPeriodDto, SalesReportDto, GetOrderCountsInteractor, GetOrderHistoryInteractor, GetOrderQueueInteractor (+16 more)

### Community 22 - "depends_on"
Cohesion: 0.30
Nodes (12): depends_on, condition, bucket, migrator, rabbitmq, redis, condition, condition (+4 more)

### Community 23 - "Role"
Cohesion: 0.24
Nodes (6): Role, Order, OrderChanged, validate_checkout(), PaymentMethod, test_insufficient_cash_leaves_order_pending()

### Community 24 - "caddy"
Cohesion: 0.08
Nodes (26): condition, create_host_path, cap_drop, command, cpus, depends_on, env_file, environment (+18 more)

### Community 25 - "rate_limiting/rate_limiter.py"
Cohesion: 0.18
Nodes (6): RedisRateLimiter, clock(), test_concurrent_same_timestamp_consumes_exact_budget(), test_idle_key_expires_and_new_request_is_allowed(), test_ip_and_endpoint_have_separate_budget(), test_window_excludes_exact_left_boundary()

### Community 26 - "x-app"
Cohesion: 0.07
Nodes (27): configs, rabbitmq, name, content, services, volumes, cache, pgdata (+19 more)

### Community 28 - "services"
Cohesion: 0.08
Nodes (24): command, depends_on, image, volumes, depends_on, image, networks, ports (+16 more)

### Community 29 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, ports, volumes, postgres

### Community 30 - "interactors/auth.py"
Cohesion: 0.13
Nodes (12): UserCreateDto, UserUpdateDto, RequestPasswordResetInteractor, VerifyEmailInteractor, ListUsersInteractor, CredentialReader, UserDeleter, UserGateway (+4 more)

### Community 31 - "RedisSessionStore"
Cohesion: 0.20
Nodes (7): InvalidTwoFactorCodeError, _build_session_key(), _build_user_key(), _hash(), RedisSessionStore, _session_key_prefix(), failures_key()

### Community 32 - "test_shop.py"
Cohesion: 0.13
Nodes (27): publish(), test_admin_edits_account_profile(), test_agreed_time_and_batch_dispatch(), test_blocked_account_cannot_redeem_new_login_challenge(), test_catalog(), test_checkout_retry_preserves_new_cart(), test_confirm_receiving_time(), test_db_rejects_empty_published_bundle() (+19 more)

### Community 33 - "environment"
Cohesion: 0.42
Nodes (22): environment, environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__HOST, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER (+14 more)

### Community 35 - "backend"
Cohesion: 0.13
Nodes (15): build, cap_drop, command, cpus, image, init, mem_limit, pull_policy (+7 more)

### Community 36 - "Signals"
Cohesion: 0.17
Nodes (8): receive(), Signals, payload(), test_invalid_broker_payload_does_not_reach_sse(), test_valid_broker_payload_preserves_wire_format(), test_counts_are_shared_without_leaking_personal_courier_count(), test_invalidation_during_read_prevents_caching_old_counts(), test_sse_buffer_keeps_most_recent_signals_and_unsubscribes()

### Community 37 - "backend"
Cohesion: 0.57
Nodes (8): healthcheck, interval, retries, test, timeout, healthcheck, healthcheck, healthcheck

### Community 38 - "migrator"
Cohesion: 0.25
Nodes (8): postgres, build, command, depends_on, image, init, condition, migrator

### Community 39 - "httpx"
Cohesion: 0.19
Nodes (4): ResendConfig, build_email_http_client(), test_resend_error_keeps_status_and_provider_message(), test_send_uses_provider_contract_and_explicit_idempotency_key()

### Community 40 - "pydantic"
Cohesion: 0.08
Nodes (17): CartItemRequest, CartItemResponse, CartResponse, DifferenceResponse, FavoritesResponse, LostItemResponse, RepeatOrderResponse, AvailabilityResponse (+9 more)

### Community 41 - "TransactionManager"
Cohesion: 0.06
Nodes (12): DeleteUserAccountInteractor, AccountGateway, EmailChangeStore, LoginChallengeStore, PasswordHasher, PasswordResetTokenStore, PasswordValidator, TaskManager (+4 more)

### Community 42 - "pytest"
Cohesion: 0.08
Nodes (14): RuleError, UserCacheSchema, test_public_slug_targets_vanish_when_expired_or_disabled(), test_delete_account_cleans_session_data_only_after_commit(), test_expired_preorder_requires_explicit_choice(), test_pending_cannot_skip_to_cooking(), test_cancel_is_terminal_and_requires_reason(), test_product_rejects_invalid_catalog_state() (+6 more)

### Community 43 - "caddy"
Cohesion: 0.14
Nodes (14): condition, depends_on, image, networks, ports, volumes, ip_range, subnet (+6 more)

### Community 44 - "services"
Cohesion: 0.12
Nodes (17): build, image, init, networks, ports, S3_IGNORE_SUBDOMAIN_BUCKETNAME, environment, image (+9 more)

### Community 45 - "v1/schemas/order.py"
Cohesion: 0.06
Nodes (25): ProductQuantityRequest, AgreementRequest, ConfirmOrderRequest, CreateOrderRequest, DeliveryResponse, DispatchErrorResponse, DispatchSuccessResponse, EditOrderRequest (+17 more)

### Community 46 - "FailureResponse"
Cohesion: 0.29
Nodes (3): FailureResponse, InvalidFieldResponse, InvalidInputResponse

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

### Community 52 - "decimal"
Cohesion: 0.17
Nodes (7): ProductCache, ProductCacheInvalidator, ProductCacheReader, ProductReader, Product, CachedProductGateway, test_late_product_fill_cannot_overwrite_current_generation()

### Community 53 - "AccountDBGateway"
Cohesion: 0.10
Nodes (13): AddressDto, SaveAddressDto, SavedAddressDto, DeleteAddressInteractor, ListAddressesInteractor, SaveAddressInteractor, AddressGateway, address() (+5 more)

### Community 54 - "redis"
Cohesion: 0.18
Nodes (11): REDISCLI_AUTH, command, cpus, environment, image, logging, mem_limit, restart (+3 more)

### Community 55 - "interactors/product.py"
Cohesion: 0.13
Nodes (11): PhotoKeyDto, ProductCreateDto, ProductUpdateDto, ReplacePhotoDto, CreateProductInteractor, ProcessMenuPhotoInteractor, ReplacePhotoInteractor, PhotoUploadStore (+3 more)

### Community 56 - "mappers/product.py"
Cohesion: 0.24
Nodes (5): ProductComponent, ProductKind, ProductCacheSchema, ProductDBMapper, test_published_bundle_retains_recipe_order()

### Community 57 - "web.py"
Cohesion: 0.28
Nodes (8): test_email_change_and_password_reset_revoke_existing_sessions(), test_read_smoke_at_15_requests_per_second(), address(), mailbox(), redis_client(), register_verified(), sign_in(), wait_ready()

### Community 58 - "routers/user.py"
Cohesion: 0.19
Nodes (5): delete_me(), get_me(), update_me(), UserProfileResponse, UserProfileUpdateRequest

### Community 60 - "support/http.py"
Cohesion: 0.28
Nodes (3): app(), photo_server(), PhotoUpload

### Community 61 - "grants"
Cohesion: 0.12
Nodes (17): migrator, PGPASSWORD, S3_IGNORE_SUBDOMAIN_BUCKETNAME, TZ, VSE_PO_99_RUNTIME_PASSWORD, command, depends_on, environment (+9 more)

### Community 62 - ".__call__"
Cohesion: 0.19
Nodes (3): AvailabilityDto, ProductAvailabilityDto, SetProductAvailabilityInteractor

### Community 63 - "typing"
Cohesion: 0.10
Nodes (15): AuthenticateInteractor, RateLimiterUnavailableError, get_optional_user(), get_session_token(), get_user(), identify_session(), require_user(), default_budget() (+7 more)

### Community 64 - "proxy"
Cohesion: 0.15
Nodes (17): networks, networks, ip_range, subnet, internal, gw_priority, gw_priority, config (+9 more)

### Community 65 - "get_settings"
Cohesion: 0.20
Nodes (7): get_settings(), test_logout_commands_revoke_only_intended_sessions(), shop(), login(), test_password_change_invalidates_old_password_and_reset_link(), test_sse_revokes_at_next_event(), test_two_factor_merges_on_login_and_rejects_reuse()

### Community 66 - "test_settings_read_falls_back_and_failed_invalidation_rolls_back"
Cohesion: 0.25
Nodes (5): RestaurantSettingsUnavailableError, default_restaurant_settings(), test_settings_read_falls_back_and_failed_invalidation_rolls_back(), test_checkout_business_rules(), test_night_and_exception()

### Community 72 - "rabbitmq"
Cohesion: 0.12
Nodes (17): source, target, RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, RABBITMQ_DEFAULT_VHOST, RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS, configs, cpus (+9 more)

### Community 82 - "main.py"
Cohesion: 0.18
Nodes (3): OriginGuard, healthz(), lifespan()

### Community 83 - "environment"
Cohesion: 0.41
Nodes (19): environment, VSE_PO_99__APP__API_BASE_URL, VSE_PO_99__APP__APP_BASE_URL, VSE_PO_99__APP__TRUSTED_PROXY_IPS, VSE_PO_99__POSTGRES__DB, VSE_PO_99__POSTGRES__PASSWORD, VSE_PO_99__POSTGRES__USER, VSE_PO_99__RABBIT__PASSWORD (+11 more)

### Community 84 - "logging"
Cohesion: 0.17
Nodes (5): get_request_id(), reset_request_id(), set_request_id(), UtcFormatter, close_container()

### Community 86 - "ProductCardDto"
Cohesion: 0.33
Nodes (5): ProductCardDto, UpdateProductInteractor, ProductGateway, ProductSaver, ProductUpdater

### Community 88 - "postgres"
Cohesion: 0.13
Nodes (15): POSTGRES_DB, POSTGRES_INITDB_ARGS, POSTGRES_PASSWORD, POSTGRES_USER, command, cpus, environment, image (+7 more)

### Community 91 - "ci-cd.yml"
Cohesion: 0.14
Nodes (12): env, UV_PYTHON, UV_PYTHON_PREFERENCE, UV_VERSION, name, on, pull_request, push (+4 more)

### Community 92 - "jobs"
Cohesion: 0.14
Nodes (14): needs, runs-on, timeout-minutes, jobs, integration, notify, quality, if (+6 more)

### Community 94 - "httpx"
Cohesion: 0.12
Nodes (13): _params(), ResendClient, AttachmentInput, AttachmentList, Email, EmailList, RetrievedAttachment, SendEmailRequest (+5 more)

### Community 97 - "x-app"
Cohesion: 0.18
Nodes (10): name, networks, volumes, pgdata, rabbitmq-data, redis_data, x-app, build (+2 more)

### Community 98 - "S3Config"
Cohesion: 0.10
Nodes (9): S3Config, PillowImageConverter, ImageConverterProvider, test_bounded_webp(), test_every_success_has_explicit_contract(), test_no_owner_writes_or_public_user_directory(), test_no_raw_request_target_in_uvicorn_log(), test_r2_public_domain() (+1 more)

### Community 100 - "healthcheck"
Cohesion: 0.44
Nodes (11): healthcheck, healthcheck, interval, retries, start_interval, start_period, test, timeout (+3 more)

### Community 102 - "scheduler"
Cohesion: 0.11
Nodes (24): depends_on, grants, rabbitmq, redis, condition, condition, condition, build (+16 more)

### Community 105 - "ProductSearchDto"
Cohesion: 0.27
Nodes (6): ProductDetailsDto, ProductPageDto, ProductSearchDto, GetProductInteractor, ListProductsInteractor, ProductCatalogReader

### Community 109 - "migrator"
Cohesion: 0.15
Nodes (13): postgres, build, command, cpus, depends_on, image, init, logging (+5 more)

### Community 110 - "datetime"
Cohesion: 0.19
Nodes (18): live(), fields(), Address, AuditEntry, Base, CartItem, CreatedAtMixin, UpdatedAtMixin (+10 more)

### Community 111 - "deploy"
Cohesion: 0.18
Nodes (12): concurrency, cancel-in-progress, group, concurrency, environment, if, needs, runs-on (+4 more)

### Community 112 - "test_router.py"
Cohesion: 0.06
Nodes (7): RateLimiter, build_v1_router(), test_rate_limit_identity_and_sensitive_budgets(), identify(), test_documented_request_examples_parse(), test_rate_limits_use_full_route_templates(), test_role_routes_use_configured_prefixes()

### Community 113 - "publish"
Cohesion: 0.15
Nodes (14): permissions, publish, image, permissions, attestations, contents, id-token, packages (+6 more)

### Community 119 - "ProductDBGateway"
Cohesion: 0.06
Nodes (15): CacheConfig, catalog_generation_key(), RedisProductCache, ProductDBGateway, CachedCatalogGateway, CatalogReadLocks, test_read_by_owner_loads_all_recipes_in_two_queries(), test_catalog_cache_generation_and_public_private_separation() (+7 more)

### Community 121 - "rabbitmq"
Cohesion: 0.25
Nodes (8): RABBITMQ_DEFAULT_PASS, RABBITMQ_DEFAULT_USER, environment, hostname, image, ports, volumes, rabbitmq

### Community 122 - "routers/account.py"
Cohesion: 0.09
Nodes (22): ChangeAccessDto, ChangeEmailDto, VerifyEmailDto, change_access(), contact(), directory(), email(), phone() (+14 more)

### Community 124 - "SessionDto"
Cohesion: 0.08
Nodes (8): SessionDto, GetActiveSessionsInteractor, LogoutAllExceptInteractor, LogoutAllInteractor, LogoutInteractor, Verify2faInteractor, SessionSigner, SessionStore

### Community 125 - "typing"
Cohesion: 0.09
Nodes (4): PostgresConfig, RabbitConfig, RedisConfig, PaginationParams

### Community 126 - "test_one_challenge_creates_one_session_under_concurrent_redemption"
Cohesion: 0.16
Nodes (7): AuthConfig, challenge_key(), digest(), EmailCodes, RedisLoginChallengeStore, token_key(), test_one_challenge_creates_one_session_under_concurrent_redemption()

### Community 127 - "bucket"
Cohesion: 0.29
Nodes (7): command, depends_on, environment, image, volumes, S3_BUCKET, bucket

### Community 130 - "exception_handlers.py"
Cohesion: 0.24
Nodes (10): conflict(), _handle_access_denied(), _handle_auth_error(), _handle_unexpected(), password_error(), register_exception_handlers(), restaurant_settings_unavailable(), rule_error() (+2 more)

### Community 131 - "routers/order.py"
Cohesion: 0.07
Nodes (46): CancelOrderDto, CompleteOrderDto, ConfirmOrderDto, EditOrderDto, OrderDto, OrderVersionDto, CancelOrderInteractor, ClaimOrderInteractor (+38 more)

### Community 133 - "LoggingConfig"
Cohesion: 0.29
Nodes (3): LoggingConfig, build_dict_config(), setup_logging()

### Community 134 - "redis"
Cohesion: 0.29
Nodes (7): REDISCLI_AUTH, command, environment, image, ports, volumes, redis

### Community 135 - "environment"
Cohesion: 0.29
Nodes (7): PGDATABASE, PGHOST, PGPASSWORD, PGUSER, VSE_PO_99_RUNTIME_PASSWORD, VSE_PO_99_RUNTIME_USER, environment

### Community 136 - "AppConfig"
Cohesion: 0.09
Nodes (10): AppConfig, ClientIPMiddleware, parse_ip(), get_ip(), get_user_agent(), _client(), test_boundary_configuration_rejects_broad_or_ambiguous_values(), test_configured_origins_are_normalized_and_deduplicated() (+2 more)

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

### Community 143 - "EventBus"
Cohesion: 0.24
Nodes (5): EventBus, Relay, test_relay_republishes_same_message_when_mark_sent_fails(), test_outbox_fanout(), test_outbox_recovery()

### Community 144 - "backend-second"
Cohesion: 0.50
Nodes (4): image, networks, ports, backend-second

### Community 145 - "RedisEmailLinkTokenStore"
Cohesion: 0.22
Nodes (3): RedisEmailLinkTokenStore, RedisOneTimeTokenStore, test_reissued_link_revokes_predecessor_and_consumes_only_once()

### Community 146 - "providers.py"
Cohesion: 0.09
Nodes (35): Settings, get_providers(), AccountGatewayProvider, AddressGatewayProvider, AddressInteractorProvider, AuthInteractorProvider, CartGatewayProvider, CartInteractorProvider (+27 more)

### Community 147 - "SessionConfig"
Cohesion: 0.15
Nodes (6): SessionConfig, ItsDangerousSessionSigner, test_revocation_denies_new_request_while_authenticated_claim_finishes(), claim(), test_delete_own_account_over_http(), redis()

### Community 151 - "image"
Cohesion: 0.33
Nodes (6): E2E_APP_IMAGE, env, needs, runs-on, timeout-minutes, image

### Community 152 - "env.py"
Cohesion: 0.09
Nodes (9): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), downgrade(), upgrade(), test_recipe_check_guards_commit_and_preserves_previous_recipe(), test_runtime_permissions_and_owner_history_guards() (+1 more)

### Community 153 - "scheduler"
Cohesion: 0.40
Nodes (5): build, command, image, init, scheduler

### Community 159 - "email/__init__.py"
Cohesion: 0.16
Nodes (8): api_error_from_response(), ResendAPIError, ResendConnectionError, ResendError, ResendWebhookVerificationError, ResendEvent, ResendEventType, ResendWebhookVerifier

### Community 163 - "json"
Cohesion: 0.39
Nodes (3): main(), dump_db_json(), _encode_decimal()

### Community 165 - "test_deployment.py"
Cohesion: 0.43
Nodes (5): test_dev_cannot_send_mail_or_touch_r2(), test_no_implicit_vps_credentials(), test_private_services_and_scheduler(), test_prod_has_one_uvicorn_worker_and_one_taskiq_worker(), test_runtime_cannot_use_migration_credentials()

### Community 167 - "require"
Cohesion: 0.14
Nodes (10): HomeDto, RestaurantSettingsDto, UpdateRestaurantSettingsInteractor, require(), RuleCode, OpeningHours, RestaurantSettings, test_api_returns_the_public_rule_code() (+2 more)

## Knowledge Gaps
- **24 isolated node(s):** `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT`, `PATH`, `VSE_PO_99__APP__RATE_LIMIT_ENABLED` (+19 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 888 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `providers.py`, `FulfillmentMethod`, `routers/cart.py`, `test_delete_scrubs_account_and_retains_order_history`, `dto/order.py`, `gateways/account.py`, `RestaurantSettings`, `interactors/auth.py`, `AccountDBGateway`, `interactors/auth.py`, `TransactionManager`, `pytest`, `AccountDBGateway`, `interactors/product.py`, `routers/user.py`, `.__call__`, `typing`, `ProductCardDto`, `ProductSearchDto`, `datetime`, `test_router.py`, `SessionDto`, `routers/order.py`, `require`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 40 inferred relationships involving `User` (e.g. with `ContactInfoDto` and `DeleteAddressInteractor`) actually correct?**
  _`User` has 40 INFERRED edges - model-reasoned connections that need verification._
- **What connects `E2E_APP_IMAGE`, `TEST_REDIS_PASSWORD`, `VSE99_E2E_PROJECT` to the rest of the system?**
  _24 weakly-connected nodes found - possible missing edges._
- **Should `FulfillmentMethod` be split into smaller, more focused modules?**
  _Cohesion score 0.11693548387096774 - nodes in this community are weakly interconnected._
- **Why does `Settings` connect `providers.py` to `routers/product.py`, `providers.py`, `storage/s3.py`, `validator.py`, `routers/auth.py`, `redis_asyncio`, `httpx`, `.get_session`, `interactors/product.py`, `routers/user.py`, `typing`, `get_settings`, `logging`, `S3Config`, `test_router.py`, `ProductDBGateway`, `typing`, `test_one_challenge_creates_one_session_under_concurrent_redemption`, `LoggingConfig`, `AppConfig`, `EmailGateway`, `RedisMailbox`, `SessionConfig`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `Settings` (e.g. with `AppConfig` and `AuthConfig`) actually correct?**
  _`Settings` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `routers/cart.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06521739130434782 - nodes in this community are weakly interconnected._