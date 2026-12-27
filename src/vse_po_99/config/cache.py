from pydantic import BaseModel, PositiveInt, computed_field


class CacheConfig(BaseModel):
    base_prefix: str = "cache"
    version_prefix: str = "v1"
    product_prefix: str = "product"
    user_prefix: str = "user"
    product_ttl_seconds: PositiveInt = 3600
    catalog_ttl_seconds: PositiveInt = 15
    restaurant_settings_ttl_seconds: PositiveInt = 300
    user_ttl_seconds: PositiveInt = 300

    @computed_field
    @property
    def user_key_prefix(self) -> str:
        return f"{self.base_prefix}:{self.version_prefix}:{self.user_prefix}"

    @computed_field
    @property
    def product_key_prefix(self) -> str:
        return f"{self.base_prefix}:{self.version_prefix}:{self.product_prefix}"
