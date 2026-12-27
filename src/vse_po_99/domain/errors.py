from enum import StrEnum


class RuleCode(StrEnum):
    ADDRESS_MISMATCH = "address_mismatch"
    ADDRESS_NOT_FOUND = "address_not_found"
    ADMIN_REQUIRED = "admin_required"
    AGREEMENT_REQUIRED = "agreement_required"
    ALREADY_DISPATCHED = "already_dispatched"
    BROWSER_REQUIRED = "browser_required"
    CASH_CHOICE = "cash_choice"
    CHOOSE_ONE_TARIFF = "choose_one_tariff"
    CLOSED = "closed"
    CONFLICTING_RECEIVE_TIME = "conflicting_receive_time"
    CONSENT_REQUIRED = "consent_required"
    DUPLICATE_PART = "duplicate_part"
    DUPLICATE_PRODUCT = "duplicate_product"
    EMPTY_BUNDLE = "empty_bundle"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    INACTIVE_SESSION = "inactive_session"
    INSUFFICIENT_CASH = "insufficient_cash"
    INVALID_ACTION = "invalid_action"
    INVALID_CODE = "invalid_code"
    INVALID_DISCOUNT = "invalid_discount"
    INVALID_HOURS = "invalid_hours"
    INVALID_ITEMS = "invalid_items"
    INVALID_KIND = "invalid_kind"
    INVALID_PARTS = "invalid_parts"
    INVALID_PASSWORD = "invalid_password"  # noqa: S105 - Public error code.
    INVALID_PAYMENT = "invalid_payment"
    INVALID_PERIOD = "invalid_period"
    INVALID_PHOTO = "invalid_photo"
    INVALID_PORTIONS = "invalid_portions"
    INVALID_WEEK = "invalid_week"
    LAST_ADMIN = "last_admin"
    LOGIN_REQUIRED = "login_required"
    MANUAL_ADDRESS_REQUIRED = "manual_address_required"
    MEDIA_UNAVAILABLE = "media_unavailable"
    MINIMUM = "minimum"
    NESTED_BUNDLE = "nested_bundle"
    NOT_FOUND = "not_found"
    OUTSIDE_HORIZON = "outside_horizon"
    OUTSIDE_HOURS = "outside_hours"
    PAYMENT_REQUIRED = "payment_required"
    PHOTO_OR_ARCHIVE = "photo_or_archive"
    PHOTO_SIZE = "photo_size"
    PICKUP_HAS_NO_FEE = "pickup_has_no_fee"
    PREORDER_ONLY = "preorder_only"
    PREORDER_TIME_EXPIRED = "preorder_time_expired"
    REASON_REQUIRED = "reason_required"
    SIMPLE_WITH_PARTS = "simple_with_parts"
    STAFF_REQUIRED = "staff_required"
    STALE_VERSION = "stale_version"
    TARIFF_REQUIRED = "tariff_required"
    UNAVAILABLE = "unavailable"
    UNEXPECTED_CASH = "unexpected_cash"


class RuleError(Exception):
    """A business rule rejected a command."""

    def __init__(self, code: RuleCode) -> None:
        self.code = code
        super().__init__(code.value)


def require(condition: object, code: RuleCode) -> None:
    if not condition:
        raise RuleError(code)
