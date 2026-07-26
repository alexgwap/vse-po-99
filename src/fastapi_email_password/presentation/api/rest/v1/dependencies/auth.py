from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import HTTPException, Request, status

from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.services.auth import AuthService
from fastapi_email_password.config.settings import Settings


@inject
async def get_user(
    request: Request,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
) -> SessionDto:
    token = request.cookies.get(settings.session.cookie_name)
    session = await service.authenticate(token) if token else None
    if session is None:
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
