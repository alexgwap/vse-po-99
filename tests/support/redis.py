import asyncio
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import pytest_asyncio
from redis.asyncio import Redis
from redis.exceptions import ConnectionError


@pytest.fixture(scope="session")
def redis_socket(pytestconfig):
    executable = pytestconfig.getoption("--redis-server") or shutil.which(
        "redis-server"
    )
    if executable is None:
        pytest.fail("Install redis-server or pass --redis-server=PATH for -m redis")
    # Keep the Unix socket path short on macOS and disable TCP completely.
    with TemporaryDirectory(prefix="vse99-redis-", dir="/tmp") as directory:
        socket = Path(directory) / "redis.sock"
        log = Path(directory) / "redis.log"
        with log.open("wb") as output:
            # The runner explicitly selects the executable, without a shell.
            process = subprocess.Popen(  # noqa: S603
                [
                    executable,
                    "--port",
                    "0",
                    "--unixsocket",
                    str(socket),
                    "--unixsocketperm",
                    "600",
                    "--save",
                    "",
                    "--appendonly",
                    "no",
                    "--dir",
                    directory,
                ],
                stdout=output,
                stderr=subprocess.STDOUT,
            )
            try:
                yield socket, process, log
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)


@pytest_asyncio.fixture
async def redis_client(redis_socket):
    socket, process, log = redis_socket
    async with Redis(unix_socket_path=str(socket), decode_responses=True) as client:
        try:
            async with asyncio.timeout(5):
                while True:
                    if process.poll() is not None:
                        pytest.fail(f"Redis stopped during startup:\n{log.read_text()}")
                    try:
                        await client.ping()
                    except ConnectionError:
                        await asyncio.sleep(0.01)
                    else:
                        break
        except TimeoutError:
            pytest.fail(f"Redis did not become ready:\n{log.read_text()}")
        yield client
