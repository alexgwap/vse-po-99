from typing import Literal, final

from pydantic import BaseModel, computed_field

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


@final
class LoggingConfig(BaseModel):
    service: str = "fastapi-email-password"
    format: str = (
        "[%(asctime)s.%(msecs)03d] %(name)s:%(lineno)-3d %(levelname)-7s"
        " [req=%(request_id)s] - %(message)s"
    )
    date_format: str = "%Y-%m-%d %H:%M:%S"
    level: LogLevel = "INFO"
    db_level: LogLevel = "WARNING"
    json_logs: bool = False
    access_log: bool = True
    to_file: bool = False
    file_path: str = "/var/log/fastapi-email-password/backend.log"
    file_max_size_mb: int = 10
    file_backup_count: int = 5
    slow_request_ms: int = 1000
    request_id_header: str = "X-Request-ID"

    @computed_field
    @property
    def max_size_bytes(self) -> int:
        return self.file_max_size_mb * 1024 * 1024
