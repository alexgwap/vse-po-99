from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from vse_po_99.infrastructure.db.json import dump_db_json

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy.ext.asyncio import AsyncSession

ROOT = Path(__file__).resolve().parents[2]
OWNER = "vse_po_99_owner"
OWNER_PASSWORD = "disposable-owner"  # noqa: S105
RUNTIME_PASSWORD = "disposable-runtime"  # noqa: S105


@dataclass(frozen=True)
class PostgresCluster:
    bin_dir: Path
    directory: Path
    port: int

    def tool(self, name: str, *args: str, **kwargs):
        # The executable comes from the test runner's explicit tool directory.
        return subprocess.run(  # noqa: S603
            [str(self.bin_dir / name), *args],
            cwd=self.directory,
            check=True,
            text=True,
            capture_output=True,
            timeout=30,
            **kwargs,
        )

    def psql(self, database: str, *args: str, **kwargs):
        return self.tool(
            "psql",
            "-X",
            "-v",
            "ON_ERROR_STOP=1",
            "-h",
            str(self.directory),
            "-p",
            str(self.port),
            "-d",
            database,
            "-U",
            OWNER,
            *args,
            **kwargs,
        )

    def alembic(self, database: str, *args: str):
        env = {
            "PATH": os.defpath,
            "VSE_PO_99__POSTGRES__HOST": "127.0.0.1",
            "VSE_PO_99__POSTGRES__PORT": str(self.port),
            "VSE_PO_99__POSTGRES__DB": database,
            "VSE_PO_99__POSTGRES__USER": OWNER,
            "VSE_PO_99__POSTGRES__PASSWORD": OWNER_PASSWORD,
        }
        return subprocess.run(  # noqa: S603
            [
                sys.executable,
                "-B",
                "-m",
                "alembic",
                "-c",
                str(ROOT / "alembic.ini"),
                *args,
            ],
            cwd=self.directory,
            env=env,
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )

    def grants(self, database: str) -> None:
        self.psql(
            database,
            "-f",
            str(ROOT / "scripts" / "grants.sql"),
            env={"PATH": os.defpath, "VSE_PO_99_RUNTIME_PASSWORD": RUNTIME_PASSWORD},
        )

    def url(self, database: str, *, owner: bool = False) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=OWNER if owner else "vse_po_99",
            password=OWNER_PASSWORD if owner else RUNTIME_PASSWORD,
            host="127.0.0.1",
            port=self.port,
            database=database,
        )


@pytest.fixture(scope="session")
def postgres_cluster(pytestconfig):
    configured = pytestconfig.getoption("--pg-bin")
    pg_ctl = Path(configured) / "pg_ctl" if configured else shutil.which("pg_ctl")
    if pg_ctl is None:
        pytest.fail("Install PostgreSQL 18 or pass --pg-bin=/path/to/bin")
    bin_dir = Path(pg_ctl).resolve().parent
    with TemporaryDirectory(prefix="vse99-pg-", dir="/tmp") as directory:
        root = Path(directory)
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        cluster = PostgresCluster(bin_dir, root, port)
        version = cluster.tool("postgres", "--version").stdout
        if not version.startswith("postgres (PostgreSQL) 18."):
            pytest.fail(f"Expected PostgreSQL 18, got {version.strip()}")
        pwfile = root / "password"
        pwfile.write_text(OWNER_PASSWORD + "\n")
        pwfile.chmod(0o600)
        data = root / "data"
        cluster.tool(
            "initdb",
            "-D",
            str(data),
            "-U",
            OWNER,
            "--pwfile",
            str(pwfile),
            "--auth-local=trust",
            "--auth-host=scram-sha-256",
            "--no-locale",
            "--encoding=UTF8",
        )
        pwfile.unlink()
        (data / "postgresql.conf").write_text(
            "listen_addresses = '127.0.0.1'\n"
            f"port = {port}\n"
            f"unix_socket_directories = '{root}'\n"
            "unix_socket_permissions = 0700\n"
        )
        log = root / "postgres.log"
        try:
            cluster.tool("pg_ctl", "-D", str(data), "-l", str(log), "-w", "start")
            actual = cluster.psql("postgres", "-Atc", "SHOW data_directory").stdout
            assert Path(actual.strip()).resolve() == data.resolve()
            yield cluster
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr or exc.stdout
            if log.exists():
                detail += "\n" + log.read_text()
            pytest.fail(detail)
        finally:
            if (data / "postmaster.pid").exists():
                cluster.tool("pg_ctl", "-D", str(data), "-m", "fast", "-w", "stop")


@pytest.fixture
def postgres_database(postgres_cluster):
    database = "test_" + uuid4().hex
    postgres_cluster.psql("postgres", "-c", f"CREATE DATABASE {database}")
    try:
        yield database
    finally:
        postgres_cluster.psql(
            "postgres", "-c", f"DROP DATABASE {database} WITH (FORCE)"
        )


@pytest_asyncio.fixture
async def pg_sessions(
    postgres_cluster, postgres_database
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    postgres_cluster.alembic(postgres_database, "upgrade", "head")
    postgres_cluster.grants(postgres_database)
    engine = create_async_engine(
        postgres_cluster.url(postgres_database),
        json_serializer=dump_db_json,
        hide_parameters=True,
    )
    try:
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        await engine.dispose()
