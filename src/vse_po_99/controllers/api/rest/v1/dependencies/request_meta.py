from typing import Annotated

# FastAPI resolves Request at runtime.
from fastapi import Depends, HTTPException, Request, status  # noqa: TC002

from vse_po_99.controllers.api.rest.client_ip import parse_ip


def get_ip(request: Request) -> str:
    if (client := request.client) is not None and (ip := parse_ip(client.host)):
        return str(ip)
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


def get_user_agent(request: Request) -> str:
    return request.headers.get("User-Agent") or ""


IpDep = Annotated[str, Depends(get_ip)]
UserAgentDep = Annotated[str, Depends(get_user_agent)]
