from fastapi import APIRouter

from fastapi_email_password.presentation.api.rest.v1.routers.auth import auth_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
