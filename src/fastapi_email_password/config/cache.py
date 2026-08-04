from pydantic import BaseModel, PositiveInt, computed_field


class CacheConfig(BaseModel):
    base_prefix: str = "cache"
    version_prefix: str = "v1"
    product_prefix: str = "product"
    user_prefix: str = "user"
    product_ttl_seconds: PositiveInt = 3600
    user_ttl_seconds: PositiveInt = 3600

    @property
    @computed_field
    def user_key_prefix(self) -> str:
        return f"{self.base_prefix}:{self.version_prefix}:{self.user_prefix}"

    @property
    @computed_field
    def product_key_prefix(self) -> str:
        return f"{self.base_prefix}:{self.version_prefix}:{self.product_prefix}"
