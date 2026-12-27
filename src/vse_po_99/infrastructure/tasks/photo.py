import logging

from dishka import FromDishka
from dishka.integrations.taskiq import inject

from vse_po_99.application.dto.product import ReplacePhotoDto
from vse_po_99.application.interactors.product import (
    ProcessMenuPhotoInteractor,
)
from vse_po_99.application.interfaces import AccountGateway
from vse_po_99.application.interfaces.photo_upload_store import (
    PhotoUploadStore,
)
from vse_po_99.domain.errors import RuleCode, RuleError
from vse_po_99.infrastructure.tasks.broker import broker

logger = logging.getLogger(__name__)


@broker.task(task_name="process_photo", retry_on_error=True, max_retries=3)
@inject(patch_module=True)
async def process_photo(
    key: str,
    kind: str,
    resource_id: str,
    author: str,
    uploads: FromDishka[PhotoUploadStore],
    accounts: FromDishka[AccountGateway],
    process: FromDishka[ProcessMenuPhotoInteractor],
) -> None:
    data = await uploads.get(key)
    if data is None:
        logger.info("Pending photo upload missing for %s", key)
        return
    try:
        user = await accounts.active_user(author)
        await process(
            ReplacePhotoDto(id=resource_id, kind=kind, data=data), user, key=key
        )
    except RuleError as exc:
        if exc.code is RuleCode.MEDIA_UNAVAILABLE:
            raise
        logger.warning("Photo upload %s declined: %s", key, exc)
    await uploads.delete(key)
