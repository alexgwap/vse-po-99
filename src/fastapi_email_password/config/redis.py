from typing import Annotated, final

from pydantic import BaseModel, Field, PositiveInt, RedisDsn, SecretStr, computed_field


@final
class RedisConfig(BaseModel):
    host: str = "localhost"
    port: Annotated[int, Field(gt=0, le=65535)] = 6379
    password: SecretStr | None = None
    default_db: PositiveInt = 0

    @computed_field
    @property
    def url(self) -> str:
        return str(
            RedisDsn.build(
                scheme="redis",
                host=self.host,
                port=self.port,
                password=self.password.get_secret_value() if self.password else None,
                path=str(self.default_db),
            )
        )
