from vse_po_99.domain.errors import RuleCode, RuleError


class AuthError(Exception):
    """Base class for auth service errors."""


class UserAlreadyExistsError(AuthError):
    """Signup attempted with an email that is already registered."""


class InvalidCredentialsError(AuthError):
    """Email/password pair did not match a user.

    Deliberately raised for both "no such user" and "wrong password" so the
    caller cannot use the response to probe which emails are registered.
    """


class EmailNotVerifiedError(AuthError):
    """Signin blocked because the user has not confirmed their email yet.

    The service re-sends a fresh confirmation link before raising this.
    """


class InvalidVerificationTokenError(AuthError):
    """Email confirmation token is unknown, already used, or expired."""


class UserNotFoundError(AuthError):
    """A previously referenced user no longer exists."""


class SamePasswordError(AuthError):
    """The user input the same password was entered."""


class InvalidResetTokenError(AuthError):
    """Password-reset token is unknown, already used, or expired."""


class LoginChallengeExpiredError(AuthError):
    """The pending-login token is missing or expired; the 2FA window closed."""


class InvalidTwoFactorCodeError(AuthError):
    """Submitted 2FA code was wrong, exhausted its attempts, or expired."""


class AccessDeniedError(Exception):
    """Caller is not allowed to act on this resource."""


class RestaurantSettingsUnavailableError(Exception):
    """Restaurant settings could not be updated consistently."""


class PasswordPolicyError(ValueError):
    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        super().__init__("Password " + "; ".join(violations))


def found[T](value: T | None) -> T:
    if value is None:
        raise RuleError(RuleCode.NOT_FOUND)
    return value
