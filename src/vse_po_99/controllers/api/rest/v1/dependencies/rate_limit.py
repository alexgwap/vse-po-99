import logging

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import HTTPException, Request, status

from vse_po_99.application.interactors.auth import AuthenticateInteractor
from vse_po_99.application.interfaces.rate_limiter import (
    RateLimiter,
    RateLimiterUnavailableError,
)
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.dependencies.auth import identify_session
from vse_po_99.controllers.api.rest.v1.dependencies.request_meta import IpDep
from vse_po_99.infrastructure.asgi import route_template

logger = logging.getLogger(__name__)

# Budgets are (requests, seconds), scoped to the method and full route template.
IP_ONLY_BUDGETS = {
    ("POST", "/auth/register"): (5, 600),
    ("GET", "/auth/verify-email/{token}"): (15, 300),
    ("POST", "/auth/verify-email"): (10, 300),
    ("POST", "/auth/login"): (6, 300),
    ("POST", "/auth/2fa/verify"): (10, 300),
    ("POST", "/auth/password-reset/request"): (3, 900),
    ("POST", "/auth/password-reset/confirm"): (6, 300),
}

ACCOUNT_BUDGETS = {
    ("POST", "/me/email"): (3, 900),
    ("POST", "/me/email/verify"): (5, 900),
    ("POST", "/auth/password/change"): (5, 900),
}


def default_budget(method: str, path: str, authenticated: bool) -> tuple[int, int]:
    if path == "/events":
        return 12, 60
    if path.endswith("/photo"):
        return 6, 60
    if (method, path) == ("POST", "/orders"):
        return 8, 60
    if method in ("GET", "HEAD"):
        return (120 if authenticated else 90), 60
    return (60 if authenticated else 30), 60


@inject
async def limit_api_route(
    request: Request,
    ip: IpDep,
    auth: FromDishka[AuthenticateInteractor],
    rate_limiter: FromDishka[RateLimiter],
    settings: FromDishka[Settings],
) -> None:
    if not settings.app.rate_limit_enabled:
        return
    path = route_template(request.scope, default="api")
    method = request.method
    route = method, path.removeprefix("/api/v1")
    ip_budget = IP_ONLY_BUDGETS.get(route)
    account_budget = ACCOUNT_BUDGETS.get(route)

    identity = None if ip_budget else await identify_session(request, auth, settings)
    subject = f"user:{identity[1].id}" if identity else f"ip:{ip}"
    maximum, window = (
        ip_budget or account_budget or default_budget(*route, bool(identity))
    )
    endpoint = f"{method}:{path}"

    try:
        limited = await rate_limiter.is_limited(maximum, window, endpoint, subject)
    except RateLimiterUnavailableError as exc:
        if ip_budget or account_budget:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Rate limit temporarily unavailable",
            ) from exc
        return

    if limited:
        logger.warning("Rate limit hit on %s (max %d / %ds)", endpoint, maximum, window)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests, please retry later",
            headers={"Retry-After": str(window)},
        )
