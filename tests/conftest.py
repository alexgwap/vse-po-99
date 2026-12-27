pytest_plugins = (
    "tests.support.redis",
    "tests.support.postgres",
    "tests.support.orders",
    "tests.support.http",
)


def pytest_addoption(parser):
    parser.addoption(
        "--redis-server",
        metavar="PATH",
        help="Redis executable used to start a private, disposable test instance",
    )
    parser.addoption(
        "--pg-bin",
        metavar="DIR",
        help="Directory holding the PostgreSQL 18 tools for a private test cluster",
    )
