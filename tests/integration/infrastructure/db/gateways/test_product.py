import pytest
from sqlalchemy import delete, event, select
from sqlalchemy.exc import DBAPIError

from tests.support.orders import LocalMenuURLs
from vse_po_99.infrastructure.db.gateways.product import ProductDBGateway
from vse_po_99.infrastructure.db.models.product import ProductComponent

pytestmark = [pytest.mark.integration, pytest.mark.postgres, pytest.mark.asyncio]


async def test_read_by_owner_loads_all_recipes_in_two_queries(pg_shop):
    async with pg_shop.sessions() as db:
        connection = (await db.connection()).sync_connection
        statements = []

        def capture(conn, cursor, statement, params, context, executemany):
            statements.append(statement)

        event.listen(connection, "before_cursor_execute", capture)
        try:
            gateway = ProductDBGateway(db, LocalMenuURLs())
            products = await gateway.read_by_owner(pg_shop.admin.id)
            assert len(statements) == 2
            statements.clear()
            assert await gateway.read_by_owner(pg_shop.chef.id) == []
            assert len(statements) == 1
        finally:
            event.remove(connection, "before_cursor_execute", capture)

    assert {product.id for product in products} == {
        pg_shop.bundle,
        pg_shop.pickup,
        *pg_shop.parts,
    }
    recipes = {
        product.id: [(p.id, p.quantity) for p in product.parts] for product in products
    }
    assert recipes == {
        pg_shop.bundle: list(zip(pg_shop.parts, (2, 1), strict=True)),
        pg_shop.pickup: [],
        pg_shop.parts[0]: [],
        pg_shop.parts[1]: [],
    }


async def test_recipe_check_guards_commit_and_preserves_previous_recipe(pg_shop):
    async with pg_shop.sessions() as editor:
        await editor.execute(
            delete(ProductComponent).where(ProductComponent.bundle == pg_shop.bundle)
        )
        with pytest.raises(DBAPIError) as failure:
            await editor.commit()
        assert failure.value.orig.sqlstate == "23514"
        await editor.rollback()

    async with pg_shop.sessions() as observer:
        portions = await observer.execute(
            select(ProductComponent.component, ProductComponent.quantity)
            .where(ProductComponent.bundle == pg_shop.bundle)
            .order_by(ProductComponent.position)
        )
        assert portions.tuples().all() == list(zip(pg_shop.parts, (2, 1), strict=True))
