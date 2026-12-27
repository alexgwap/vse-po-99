from functools import lru_cache
from typing import final

from pydantic_settings import BaseSettings, SettingsConfigDict

from vse_po_99.config.app import AppConfig
from vse_po_99.config.auth import AuthConfig
from vse_po_99.config.cache import CacheConfig
from vse_po_99.config.logging import LoggingConfig
from vse_po_99.config.password import PasswordConfig
from vse_po_99.config.postgres import PostgresConfig
from vse_po_99.config.rabbit import RabbitConfig
from vse_po_99.config.redis import RedisConfig
from vse_po_99.config.resend import ResendConfig
from vse_po_99.config.s3 import S3Config
from vse_po_99.config.session import SessionConfig


@final
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_file=".env",
        env_prefix="VSE_PO_99__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app: AppConfig = AppConfig()
    auth: AuthConfig = AuthConfig()
    cache: CacheConfig = CacheConfig()
    log: LoggingConfig = LoggingConfig()
    password: PasswordConfig = PasswordConfig()
    postgres: PostgresConfig = PostgresConfig()
    rabbit: RabbitConfig = RabbitConfig()
    redis: RedisConfig = RedisConfig()
    resend: ResendConfig = ResendConfig()
    s3: S3Config = S3Config()
    session: SessionConfig = SessionConfig()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
