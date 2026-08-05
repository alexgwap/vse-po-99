from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import Depends, HTTPException, Request, status

from fastapi_email_password.config.settings import Settings


@inject
def get_ip(request: Request, settings: FromDishka[Settings]) -> str:
    if settings.app.behind_cf_tunnel:
        ip = request.headers.get("CF-Connecting-IP")
    elif settings.app.behind_nginx:
        ip = request.headers.get("X-Real-IP")
    else:
        ip = None

    # Fall back to the direct socket peer when the trusted proxy header is
    # absent (e.g. hitting the backend directly instead of through nginx).
    if ip is None and (client := request.client) is not None:
        ip = client.host

    if ip is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return ip


def get_user_agent(request: Request) -> str:
    return request.headers.get("User-Agent") or ""


IpDep = Annotated[str, Depends(get_ip)]
UserAgentDep = Annotated[str, Depends(get_user_agent)]
