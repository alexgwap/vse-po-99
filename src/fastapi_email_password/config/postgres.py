from typing import Annotated, final

from pydantic import (
    BaseModel,
    Field,
    PositiveInt,
    PostgresDsn,
    SecretStr,
    computed_field,
)


@final
class PostgresConfig(BaseModel):
    host: str = "localhost"
    db: str = "fastapi_app"
    user: str = "postgres"
    password: SecretStr = SecretStr("postgres")
    port: Annotated[int, Field(gt=0, le=65535)] = 5432
    pool_size: PositiveInt = 10
    pool_pre_ping: bool = True
    pool_recycle: PositiveInt = 1800
    max_overflow: PositiveInt = 20

    @computed_field
    @property
    def url(self) -> PostgresDsn:
        """Constructs the async PostgreSQL DSN used by SQLAlchemy."""
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            path=self.db,
        )
