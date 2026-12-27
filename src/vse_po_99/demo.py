"""Local demo data. Never touches external storage or delivers email."""

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from dishka import make_async_container
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from vse_po_99.application.dto.product import (
    ProductCreateDto,
    ProductUpdateDto,
    ReplacePhotoDto,
)
from vse_po_99.application.interactors.product import (
    CreateProductInteractor,
    ProcessMenuPhotoInteractor,
    UpdateProductInteractor,
)
from vse_po_99.application.interactors.restaurant import (
    SaveContentInteractor,
)
from vse_po_99.application.interfaces import AccountGateway
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.schemas.product import (
    ProductRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.restaurant import (
    ContentRequest,
)
from vse_po_99.infrastructure.db.models.product import Product
from vse_po_99.infrastructure.db.models.restaurant import Content
from vse_po_99.ioc.di import get_providers

data = json.loads(Path(__file__).with_name("demo.json").read_text())
DEMO = data["products"]
GROUPS = data["groups"]


async def seed(scope, uid, images):
    settings = await scope.get(Settings)
    if (
        settings.postgres.host not in ("postgres", "localhost", "127.0.0.1")
        or settings.postgres.db not in ("fastapi_app", "vse_po_99_test")
        or settings.s3.endpoint_url.host
        not in ("moto", "minio", "localhost", "127.0.0.1")
    ):
        raise ValueError("Demo requires local database and object storage")
    user = await (await scope.get(AccountGateway)).active_user(uid)
    user.require_admin()
    create = await scope.get(CreateProductInteractor)
    update = await scope.get(UpdateProductInteractor)
    save_content = await scope.get(SaveContentInteractor)
    photo = await scope.get(ProcessMenuPhotoInteractor)
    db = await scope.get(AsyncSession)
    products = await db.scalars(
        select(Product).where(Product.slug.in_([f"demo-{slug}" for slug in DEMO]))
    )
    existing_products = {product.slug: product for product in products}
    ids = {}
    for slug, (name, price, ingredients) in DEMO.items():
        key = "demo-" + slug
        item = existing_products.get(key)
        if item and (item.published_at or item.archived):
            ids[slug] = item.id
            continue
        bundle = slug == "set"
        parts = (
            [{"id": ids["crunch"], "quantity": 2}, {"id": ids["banzai"], "quantity": 1}]
            if bundle
            else []
        )
        body = ProductRequest.model_validate(
            {
                "name": name,
                "slug": key,
                "price": price,
                "ingredients": ingredients,
                "description": "Демонстрационная цена и состав. Требуют сверки.",
                "old_price": 290 if slug == "crunch" else None,
                "new": slug == "tempura",
                "parts": parts,
                "kind": "BUNDLE" if bundle else "SIMPLE",
            }
        )
        pid = (
            item.id
            if item
            else (await create(ProductCreateDto(**body.product_fields()), user)).id
        )
        ids[slug] = pid
        path = images / (slug + ".jpg")
        if path.is_file() and path.stat().st_size <= settings.s3.max_upload_bytes:
            await photo(
                ReplacePhotoDto(
                    id=pid,
                    kind="product",
                    data=await asyncio.to_thread(path.read_bytes),
                ),
                user,
            )
            await update(
                ProductUpdateDto(
                    id=pid,
                    **body.model_copy(update={"published": True}).product_fields(),
                ),
                user,
            )
    existing_sections = set(
        await db.scalars(
            select(Content.slug).where(
                Content.slug.in_([f"demo-section-{i}" for i in range(len(GROUPS))])
            )
        )
    )
    for i, (name, keys) in enumerate(GROUPS):
        slug = f"demo-section-{i}"
        if slug not in existing_sections:
            data = ContentRequest.model_validate(
                {
                    "slug": slug,
                    "kind": "collection" if i >= 5 else "category",
                    "title": name,
                    "position": i,
                    "products": [ids[k] for k in keys],
                    "upsell": i == 5,
                }
            )
            await save_content(data.to_dto(), user)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("admin", type=UUID)
    parser.add_argument("images", type=Path)
    args = parser.parse_args()
    container = make_async_container(*get_providers())
    try:
        async with container() as scope:
            await seed(scope, str(args.admin), args.images)
    finally:
        await container.close()


if __name__ == "__main__":
    asyncio.run(main())
