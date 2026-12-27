import pytest

from vse_po_99.config.cache import CacheConfig

pytestmark = pytest.mark.unit


def test_cache_prefixes_are_namespaced_strings():
    settings = CacheConfig(base_prefix="store", version_prefix="v7")
    assert settings.user_key_prefix == "store:v7:user"
    assert settings.product_key_prefix == "store:v7:product"
