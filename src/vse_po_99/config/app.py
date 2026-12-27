from ipaddress import IPv4Network, IPv6Network
from typing import Annotated, Literal, Self, final

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    BeforeValidator,
    StringConstraints,
    TypeAdapter,
    computed_field,
    field_validator,
    model_validator,
)

ApiPrefix = Annotated[str, StringConstraints(pattern=r"^(?:/[A-Za-z0-9_-]+)+$")]
ProxyNetwork = IPv4Network | IPv6Network
_http_url = TypeAdapter(AnyHttpUrl)


def _normalize_origin(value: object) -> str:
    url = _http_url.validate_python(value)
    if (
        "*" in str(url.host)
        or url.username is not None
        or url.password is not None
        or url.path != "/"
        or url.query is not None
        or url.fragment is not None
    ):
        raise ValueError("expected a single HTTP(S) origin without a path")
    return str(url).removesuffix("/")


HttpOrigin = Annotated[str, BeforeValidator(_normalize_origin)]


@final
class AppConfig(BaseModel):
    debug: bool = False
    trusted_proxy_ips: tuple[ProxyNetwork, ...] = ()
    client_ip_header: Literal["x-forwarded-for", "x-real-ip", "cf-connecting-ip"] = (
        "x-forwarded-for"
    )
    app_base_url: HttpOrigin = "http://localhost:5173"
    api_base_url: HttpOrigin = "http://localhost:8000"
    cors_extra_origins: tuple[HttpOrigin, ...] = ()
    email_confirmation_path: str = "/confirmation"
    password_reset_path: str = "/reset"  # noqa: S105
    domain: str = "localhost"
    root_path: str = ""
    admin_api_prefix: ApiPrefix = "/admin"
    staff_api_prefix: ApiPrefix = "/staff"
    rate_limit_enabled: bool = True

    @field_validator("trusted_proxy_ips")
    @classmethod
    def validate_proxy_networks(
        cls, networks: tuple[ProxyNetwork, ...]
    ) -> tuple[ProxyNetwork, ...]:
        if any(network.prefixlen == 0 for network in networks):
            raise ValueError("trusted proxies must not include all IP addresses")
        return networks

    @model_validator(mode="after")
    def validate_role_api_prefixes(self) -> Self:
        if self.admin_api_prefix == self.staff_api_prefix:
            raise ValueError("admin_api_prefix and staff_api_prefix must be different")
        return self

    @computed_field
    @property
    def allowed_hosts(self) -> list[str]:
        return [self.domain, "127.0.0.1", "localhost"]

    @computed_field
    @property
    def cors_origins(self) -> list[str]:
        origins = [self.app_base_url, *self.cors_extra_origins]
        if self.debug:
            origins += ["http://localhost:3000", "http://localhost:8080"]
        return list(dict.fromkeys(origins))

    @computed_field
    @property
    def email_confirmation_base_url(self) -> str:
        return f"{self.app_base_url}{self.email_confirmation_path}"
