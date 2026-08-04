from dataclasses import dataclass
from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException, status

from fastapi_email_password.application.dto.photo import PhotoOwnerType
from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.interactors.photo import (
    CompletePhotoUploadInteractor,
    DeletePhotoInteractor,
    GetPhotoUrlInteractor,
    RequestPhotoUploadInteractor,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import (
    UserSessionDep,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.rate_limit import (
    rate_limit,
)
from fastapi_email_password.controllers.api.rest.v1.schemas.photo import (
    PhotoCompleteRequest,
    PhotoUploadRequest,
    PhotoUploadResponse,
    PhotoUrlResponse,
)

photos_router = APIRouter(
    prefix="/photos",
    tags=["photos"],
    route_class=DishkaRoute,
)


def _resolve_owner_id(
    owner_type: PhotoOwnerType, owner_id: str | None, user: SessionDto
) -> str:
    if owner_type is PhotoOwnerType.USER:
        return user.user_id
    if owner_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="owner_id is required for product photos.",
        )
    return owner_id


@dataclass(frozen=True, slots=True)
class ResolvedOwner:
    type: PhotoOwnerType
    id: str


def resolve_owner_from_query(
    owner_type: PhotoOwnerType,
    user: UserSessionDep,
    owner_id: str | None = None,
) -> ResolvedOwner:
    resolved_id = _resolve_owner_id(owner_type, owner_id, user)
    return ResolvedOwner(type=owner_type, id=resolved_id)


OwnerDep = Annotated[ResolvedOwner, Depends(resolve_owner_from_query)]


@photos_router.post(
    "/upload",
    status_code=status.HTTP_200_OK,
    response_model=PhotoUploadResponse,
    dependencies=[rate_limit("photo_upload", 10, 60)],
)
async def request_upload(
    upload: PhotoUploadRequest,
    user: UserSessionDep,
    interactor: FromDishka[RequestPhotoUploadInteractor],
) -> PhotoUploadResponse:
    owner_id = _resolve_owner_id(upload.owner_type, upload.owner_id, user)
    presigned = await interactor(
        content_type=upload.content_type,
        size=upload.size,
        owner_type=upload.owner_type,
        owner_id=owner_id,
        created_by=user.user_id,
    )
    return PhotoUploadResponse.from_dto(presigned)


@photos_router.post(
    "/complete",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[rate_limit("photo_complete", 10, 60)],
)
async def complete_upload(
    completion: PhotoCompleteRequest,
    user: UserSessionDep,
    interactor: FromDishka[CompletePhotoUploadInteractor],
) -> None:
    await interactor(key=completion.key, caller_id=user.user_id)


@photos_router.get(
    "/download",
    status_code=status.HTTP_200_OK,
    response_model=PhotoUrlResponse,
)
async def get_download_url(
    owner: OwnerDep,
    interactor: FromDishka[GetPhotoUrlInteractor],
) -> PhotoUrlResponse:
    url = await interactor(owner_type=owner.type, owner_id=owner.id)
    return PhotoUrlResponse(url=url)


@photos_router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_photo(
    owner: OwnerDep,
    interactor: FromDishka[DeletePhotoInteractor],
) -> None:
    await interactor(owner_type=owner.type, owner_id=owner.id)
