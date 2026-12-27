from uuid import UUID

from pydantic import BaseModel, Field, PositiveInt

from vse_po_99.domain.order import OrderAction


class OrderMessage(BaseModel):
    schema_version: int = Field(alias="schema", strict=True, ge=1, le=1)
    id: UUID
    ticket: UUID
    version: PositiveInt = Field(strict=True)
    action: OrderAction
