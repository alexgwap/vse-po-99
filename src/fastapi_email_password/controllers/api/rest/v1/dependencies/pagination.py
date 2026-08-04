from typing import Annotated

from fastapi import Query

from fastapi_email_password.controllers.api.rest.v1.schemas.pagination import (
    PaginationParams,
)

PaginationDep = Annotated[PaginationParams, Query()]
