from typing import final

from pydantic import BaseModel, computed_field


@final
class AppConfig(BaseModel):
    debug: bool = False
    app_base_url: str = "http://localhost:5173"
    api_base_url: str = "http://localhost:8000"
    domain: str = "localhost"
    root_path: str = ""

    @computed_field
    @property
    def allowed_hosts(self) -> list[str]:
        return [self.domain, "127.0.0.1", "localhost"]

    @computed_field
    @property
    def cors_origins(self) -> list[str]:
        origins = [self.app_base_url]
        if self.debug:
            origins += ["http://localhost:3000", "http://localhost:8080"]
        return origins
