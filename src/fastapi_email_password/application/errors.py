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


class UploadError(Exception):
    """Base class for photo-upload errors."""


class InvalidContentTypeError(UploadError):
    """Requested upload content type is not in the allow-list."""


class FileTooLargeError(UploadError):
    """Declared upload size exceeds the configured maximum."""


class UploadIntentNotFoundError(UploadError):
    """The one-time upload intent is unknown, already used, or expired."""


class UploadForbiddenError(UploadError):
    """Caller is not the creator of this upload intent."""


class UploadObjectMissingError(UploadError):
    """Completion requested but no object was actually uploaded to the key."""


class PhotoOwnerNotFoundError(UploadError):
    """The user/product the photo should attach to no longer exists."""


class PhotoNotFoundError(UploadError):
    """The requested owner has no photo attached."""


class AccessDeniedError(Exception):
    """Caller is not allowed to act on this resource."""
