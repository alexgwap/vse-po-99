import logging

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import Depends, HTTPException, status

from fastapi_email_password.application.interfaces import RateLimiter
from fastapi_email_password.config.settings import Settings
from fastapi_email_password.controllers.api.rest.v1.dependencies.request_meta import (
    IpDep,
)

logger = logging.getLogger(__name__)


def rate_limit(
    endpoint: str,
    max_requests: int,
    window: int,
):
    @inject
    async def dependency(
        ip: IpDep,
        rate_limiter: FromDishka[RateLimiter],
        settings: FromDishka[Settings],
    ):
        if not settings.app.rate_limit_enabled:
            return
        if await rate_limiter.is_limited(max_requests, window, endpoint, ip):
            logger.warning(
                "Rate limit hit on %s for ip %s (max %d / %ds)",
                endpoint,
                ip,
                max_requests,
                window,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests, please retry later",
                headers={"Retry-After": str(window)},
            )

    return Depends(dependency)
