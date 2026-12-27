from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute

from vse_po_99.controllers.api.rest.v1.dependencies.rate_limit import (
    limit_api_route,
)
from vse_po_99.controllers.api.rest.v1.routers.account import (
    account_router,
    admin_account_router,
)
from vse_po_99.controllers.api.rest.v1.routers.address import (
    addresses_router,
)
from vse_po_99.controllers.api.rest.v1.routers.auth import auth_router
from vse_po_99.controllers.api.rest.v1.routers.cart import cart_router
from vse_po_99.controllers.api.rest.v1.routers.events import events
from vse_po_99.controllers.api.rest.v1.routers.order import (
    orders_router,
    staff_orders_router,
)
from vse_po_99.controllers.api.rest.v1.routers.product import (
    admin_products_router,
    products_router,
    staff_products_router,
)
from vse_po_99.controllers.api.rest.v1.routers.report import (
    admin_reports_router,
    reports_router,
    staff_reports_router,
)
from vse_po_99.controllers.api.rest.v1.routers.restaurant import (
    admin_restaurant_router,
    restaurant_router,
)
from vse_po_99.controllers.api.rest.v1.routers.user import users_router
from vse_po_99.controllers.api.rest.v1.schemas.common import rate_limit_response

if TYPE_CHECKING:
    from vse_po_99.config.app import AppConfig


def build_v1_router(config: AppConfig) -> APIRouter:
    router = APIRouter(
        prefix="/api/v1",
        dependencies=[Depends(limit_api_route)],
        responses=rate_limit_response,
    )
    unprefixed_routers = (
        auth_router,
        users_router,
        events,
        account_router,
        products_router,
        restaurant_router,
        addresses_router,
        cart_router,
        orders_router,
        reports_router,
    )
    reserved_segments = {
        route.path.split("/", 2)[1]
        for group in unprefixed_routers
        for route in group.routes
        if isinstance(route, APIRoute)
    }
    for prefix in (config.admin_api_prefix, config.staff_api_prefix):
        if prefix.split("/", 2)[1] in reserved_segments:
            raise ValueError(f"API prefix {prefix!r} conflicts with an existing route")

    for group in unprefixed_routers:
        router.include_router(group)

    admin_router = APIRouter()
    admin_router.include_router(admin_account_router)
    admin_router.include_router(admin_products_router)
    admin_router.include_router(admin_restaurant_router)
    admin_router.include_router(admin_reports_router)
    router.include_router(admin_router, prefix=config.admin_api_prefix)

    staff_router = APIRouter()
    staff_router.include_router(staff_products_router)
    staff_router.include_router(staff_orders_router)
    staff_router.include_router(staff_reports_router)
    router.include_router(staff_router, prefix=config.staff_api_prefix)
    return router
