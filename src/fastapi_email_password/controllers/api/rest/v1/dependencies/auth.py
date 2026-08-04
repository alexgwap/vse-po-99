import logging
from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import Depends, HTTPException, Request, status

from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.interactors.auth import AuthenticateInteractor
from fastapi_email_password.config.settings import Settings

logger = logging.getLogger(__name__)


@inject
async def get_user(
    request: Request,
    authenticate: FromDishka[AuthenticateInteractor],
    settings: FromDishka[Settings],
) -> SessionDto:
    token = request.cookies.get(settings.session.cookie_name)
    session = await authenticate(token) if token else None
    if session is None:
        logger.info("Unauthenticated request rejected (401)")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return session


@inject
async def get_session_token(
    request: Request,
    settings: FromDishka[Settings],
) -> str:
    token = request.cookies.get(settings.session.cookie_name)
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return token


UserSessionDep = Annotated[SessionDto, Depends(get_user)]
SessionTokenDep = Annotated[str, Depends(get_session_token)]
