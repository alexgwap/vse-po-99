from fastapi import APIRouter

from fastapi_email_password.controllers.api.rest.v1.routers.auth import auth_router
from fastapi_email_password.controllers.api.rest.v1.routers.photo import photos_router
from fastapi_email_password.controllers.api.rest.v1.routers.product import (
    products_router,
)
from fastapi_email_password.controllers.api.rest.v1.routers.user import users_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(products_router)
v1_router.include_router(photos_router)
v1_router.include_router(users_router)
