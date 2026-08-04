from typing import Annotated, final

from pydantic import AmqpDsn, BaseModel, Field, SecretStr, computed_field


@final
class RabbitConfig(BaseModel):
    host: str = "localhost"
    port: Annotated[int, Field(gt=0, le=65535)] = 5672
    user: str = "guest"
    password: SecretStr = SecretStr("guest")
    vhost: str = "/"
    queue: str = "fastapi_app.tasks"
    dead_letter_queue: str = "fastapi_app.tasks.dlq"

    @computed_field
    @property
    def url(self) -> AmqpDsn:
        return AmqpDsn.build(
            scheme="amqp",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            path=self.vhost.lstrip("/"),
        )
