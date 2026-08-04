from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from fastapi_email_password.application.interfaces import PublicUrlBuilder
    from fastapi_email_password.domain.user import User


class UserProfileResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    is_verified: bool
    photo_url: str | None = None

    @classmethod
    def from_domain(
        cls, user: User, url_builder: PublicUrlBuilder
    ) -> UserProfileResponse:
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_verified=user.is_verified,
            photo_url=(
                url_builder.public_url(user.photo_key)
                if user.photo_key is not None
                else None
            ),
        )


class UserPublicResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str

    @classmethod
    def from_domain(
        cls, user: User, url_builder: PublicUrlBuilder
    ) -> UserPublicResponse:
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            photo_url=url_builder.public_url(user.photo_key)
            if user.photo_key is not None
            else None,
        )


class UserProfileUpdateRequest(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
