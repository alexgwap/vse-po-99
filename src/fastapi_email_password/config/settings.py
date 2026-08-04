from functools import lru_cache
from typing import final

from pydantic_settings import BaseSettings, SettingsConfigDict

from fastapi_email_password.config.app import AppConfig
from fastapi_email_password.config.auth import AuthConfig
from fastapi_email_password.config.cache import CacheConfig
from fastapi_email_password.config.logging import LoggingConfig
from fastapi_email_password.config.password import PasswordConfig
from fastapi_email_password.config.postgres import PostgresConfig
from fastapi_email_password.config.rabbit import RabbitConfig
from fastapi_email_password.config.redis import RedisConfig
from fastapi_email_password.config.resend import ResendConfig
from fastapi_email_password.config.s3 import S3Config
from fastapi_email_password.config.session import SessionConfig


@final
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_file=".env",
        env_prefix="FEP__",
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
