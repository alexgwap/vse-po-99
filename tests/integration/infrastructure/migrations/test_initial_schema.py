import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

pytestmark = [pytest.mark.integration, pytest.mark.postgres]


def test_baseline_up_down_and_runtime_grants(postgres_cluster, postgres_database):
    cluster = postgres_cluster
    database = postgres_database
    cluster.alembic(database, "upgrade", "head")
    assert (
        cluster.psql(
            database, "-Atc", "SELECT version_num FROM alembic_version"
        ).stdout.strip()
        == "e268d125d51a"
    )
    assert (
        cluster.psql(
            database,
            "-Atc",
            """
        SELECT EXISTS (
            SELECT FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'users'
              AND column_name = 'deleted_at'
        )
        """,
        ).stdout.strip()
        == "t"
    )
    cluster.alembic(database, "check")
    cluster.alembic(database, "downgrade", "base")
    assert (
        cluster.psql(
            database, "-Atc", "SELECT to_regclass('public.orders') IS NULL"
        ).stdout.strip()
        == "t"
    )

    cluster.alembic(database, "upgrade", "head")
    cluster.grants(database)
    cluster.grants(database)
    assert (
        cluster.psql(
            database,
            "-Atc",
            """
        SELECT
            EXISTS (SELECT FROM pg_extension WHERE extname = 'pg_trgm'),
            to_regclass('public.ix_products_search_trgm') IS NOT NULL,
            to_regclass('public.one_default') IS NOT NULL,
            to_regclass('public.unsent') IS NOT NULL,
            (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal
             AND tgname IN ('immutable_audit', 'immutable_history')),
            (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal
             AND tgname IN ('recipe_part', 'recipe_product') AND tginitdeferred),
            (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal
             AND tgname = 'touch_updated_at'),
            has_sequence_privilege('vse_po_99', 'orders_number_seq', 'USAGE'),
            NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
        FROM pg_roles WHERE rolname = 'vse_po_99'
    """,
        ).stdout.strip()
        == "t|t|t|t|2|2|7|t|t"
    )


@pytest.mark.asyncio
async def test_runtime_permissions_and_owner_history_guards(
    pg_sessions, postgres_cluster, postgres_database
):
    async with pg_sessions() as runtime:
        assert await runtime.scalar(text("SELECT current_user")) == "vse_po_99"
        assert await runtime.scalar(
            text("SELECT has_table_privilege(current_user, 'history', 'INSERT')")
        )
        assert await runtime.scalar(
            text("SELECT has_table_privilege(current_user, 'orders', 'UPDATE')")
        )
        for statement in (
            "DELETE FROM orders WHERE false",
            "UPDATE users SET first_name = 'x' WHERE false RETURNING id",
            "UPDATE history SET action = 'x' WHERE false",
            "DELETE FROM audit WHERE false",
            "TRUNCATE history",
        ):
            if statement.startswith("UPDATE users"):
                assert (await runtime.execute(text(statement))).all() == []
                await runtime.rollback()
                continue
            with pytest.raises(DBAPIError) as failure:
                await runtime.execute(text(statement))
            assert failure.value.orig.sqlstate == "42501"
            await runtime.rollback()

    engine = create_async_engine(postgres_cluster.url(postgres_database, owner=True))
    try:
        async with engine.connect() as owner:
            for statement in (
                "UPDATE history SET action = 'x' WHERE false",
                "DELETE FROM audit WHERE false",
                "TRUNCATE history",
            ):
                with pytest.raises(DBAPIError, match="immutable business history"):
                    await owner.execute(text(statement))
                await owner.rollback()
    finally:
        await engine.dispose()
