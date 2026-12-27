import logging
from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import Depends, HTTPException, Request, status

from vse_po_99.application.dto.session import SessionDto
from vse_po_99.application.interactors.auth import AuthenticateInteractor
from vse_po_99.config.settings import Settings
from vse_po_99.domain.errors import RuleCode, RuleError
from vse_po_99.domain.user import User

logger = logging.getLogger(__name__)


async def identify_session(
    request: Request,
    auth: AuthenticateInteractor,
    settings: Settings,
) -> tuple[SessionDto, User] | None:
    if not hasattr(request.state, "session_identity"):
        token = request.cookies.get(settings.session.cookie_name)
        request.state.session_identity = await auth.identify(token) if token else None
    return request.state.session_identity


@inject
async def get_user(
    request: Request,
    authenticate: FromDishka[AuthenticateInteractor],
    settings: FromDishka[Settings],
) -> SessionDto:
    identity = await identify_session(request, authenticate, settings)
    if identity is None:
        logger.info("Unauthenticated request rejected (401)")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return identity[0]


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


@inject
async def get_optional_user(
    request: Request,
    auth: FromDishka[AuthenticateInteractor],
    settings: FromDishka[Settings],
) -> User | None:
    identity = await identify_session(request, auth, settings)
    return identity[1] if identity is not None else None


OptionalUserDep = Annotated[User | None, Depends(get_optional_user)]


async def require_user(user: OptionalUserDep) -> User:
    if user is None:
        raise RuleError(RuleCode.LOGIN_REQUIRED)
    return user


CurrentUserDep = Annotated[User, Depends(require_user)]
