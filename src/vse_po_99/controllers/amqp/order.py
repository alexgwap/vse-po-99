import logging

from dishka import FromDishka  # noqa: TC002 - FastStream reads this annotation
from pydantic import ValidationError

from vse_po_99.controllers.amqp.schemas.order import OrderMessage
from vse_po_99.infrastructure.events import (
    Signals,  # noqa: TC001 - FastStream reads this annotation
)

logger = logging.getLogger(__name__)


async def receive(message: dict, signals: FromDishka[Signals]) -> None:
    try:
        event = OrderMessage.model_validate(message)
    except ValidationError:
        logger.warning("Ignoring invalid order event")
        return
    signals.notify(event.model_dump(mode="json", by_alias=True))
