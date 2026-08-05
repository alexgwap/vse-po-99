from typing import final

from pydantic import BaseModel, computed_field


@final
class AppConfig(BaseModel):
    debug: bool = False
    behind_cf_tunnel: bool = False
    behind_nginx: bool = True
    app_base_url: str = "http://localhost:5173"
    api_base_url: str = "http://localhost:8000"
    email_confirmation_path: str = "/confirmation"
    password_reset_path: str = "/reset"  # noqa: S105
    domain: str = "localhost"
    root_path: str = ""
    rate_limit_enabled: bool = True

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

    @computed_field
    @property
    def email_confirmation_base_url(self) -> str:
        return f"{self.app_base_url}{self.email_confirmation_path}"
