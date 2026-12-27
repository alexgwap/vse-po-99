import logging

from dishka import FromDishka, make_async_container
from dishka.integrations.taskiq import inject, setup_dishka
from taskiq import TaskiqEvents, TaskiqScheduler
from taskiq.schedule_sources import LabelScheduleSource

from vse_po_99.config.settings import get_settings
from vse_po_99.infrastructure.events import Relay
from vse_po_99.infrastructure.logging import setup_logging
from vse_po_99.infrastructure.tasks import (
    email,  # noqa: F401
    photo,  # noqa: F401
)
from vse_po_99.infrastructure.tasks.broker import broker
from vse_po_99.ioc.di import get_providers

setup_logging(get_settings().log)
logging.getLogger(__name__).info("Taskiq worker container initialised")

container = make_async_container(*get_providers())
setup_dishka(container, broker)

__all__ = ["broker"]


@broker.task(schedule=[{"cron": "* * * * *"}])
@inject(patch_module=True)
async def drain_outbox(relay: FromDishka[Relay]):
    await relay.flush()


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def close_container(state):
    await container.close()


scheduler = TaskiqScheduler(broker, sources=[LabelScheduleSource(broker)])
