from typing import Annotated

from fastapi import Query

from vse_po_99.controllers.api.rest.v1.schemas.pagination import (
    PaginationParams,
)

PaginationDep = Annotated[PaginationParams, Query()]
