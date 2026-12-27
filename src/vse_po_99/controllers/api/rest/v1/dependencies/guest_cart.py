import hashlib
import secrets
from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import Depends, Request, Response

from vse_po_99.application.interfaces import SessionSigner
from vse_po_99.config.settings import Settings

GUEST_CART_COOKIE_NAME = "vse_po_99_guest"


@inject
async def read_guest_cart_id(
    request: Request, signer: FromDishka[SessionSigner]
) -> str | None:
    token = signer.unsign(request.cookies.get(GUEST_CART_COOKIE_NAME, ""))
    if token and token.startswith("guest:"):
        return hashlib.sha256(token.encode()).hexdigest()
    return None


ExistingGuestCartDep = Annotated[str | None, Depends(read_guest_cart_id)]


@inject
async def ensure_guest_cart_id(
    guest_cart_id: ExistingGuestCartDep,
    response: Response,
    signer: FromDishka[SessionSigner],
    settings: FromDishka[Settings],
) -> str:
    if guest_cart_id is not None:
        return guest_cart_id
    token = "guest:" + secrets.token_urlsafe(32)
    response.set_cookie(
        GUEST_CART_COOKIE_NAME,
        signer.sign(token),
        max_age=31536000,
        httponly=True,
        secure=settings.session.cookie_secure,
        samesite="lax",
    )
    return hashlib.sha256(token.encode()).hexdigest()


GuestCartDep = Annotated[str, Depends(ensure_guest_cart_id)]
