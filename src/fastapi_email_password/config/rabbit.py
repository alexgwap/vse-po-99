from typing import final

from pydantic import AmqpDsn, BaseModel, SecretStr, computed_field

from yokassa_fastapi.config.fields import PortInt


@final
class RabbitConfig(BaseModel):
    """RabbitMQ broker settings for the taskiq worker (payments/refunds/webhooks).

    ``url`` is the AMQP DSN consumed by the taskiq-aio-pika broker; ``queue`` and
    ``dead_letter_queue`` name the primary and poison-message queues.
    """

    host: str = "localhost"
    port: PortInt = 5672
    user: str = "guest"
    password: SecretStr = SecretStr("guest")
    vhost: str = "/"
    queue: str = "yokassa.tasks"
    dead_letter_queue: str = "yokassa.tasks.dlq"

    @computed_field
    @property
    def url(self) -> AmqpDsn:
        """AMQP DSN for the broker.

        pydantic prepends the ``/`` separator, so ``path`` must not include a
        leading one — a ``"/"`` vhost becomes a bare trailing slash (the broker
        default), any other value the named vhost.
        """
        return AmqpDsn.build(
            scheme="amqp",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            path=self.vhost.lstrip("/"),
        )
