from ipaddress import IPv6Address, ip_address
from typing import TYPE_CHECKING

from starlette.datastructures import Headers

if TYPE_CHECKING:
    from ipaddress import IPv4Address

    from starlette.types import ASGIApp, Receive, Scope, Send

    from vse_po_99.config.app import AppConfig

    type IPAddress = IPv4Address | IPv6Address


def parse_ip(value: str) -> IPAddress | None:
    if "%" in value:  # Interface scope IDs are local to the sender.
        return None
    try:
        address = ip_address(value.strip())
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


class ClientIPMiddleware:
    def __init__(self, app: ASGIApp, config: AppConfig) -> None:
        self.app = app
        self.networks = config.trusted_proxy_ips
        self.header = config.client_ip_header

    def _is_trusted(self, address: IPAddress) -> bool:
        return any(address in network for network in self.networks)

    def _forwarded_ip(self, headers: Headers) -> IPAddress | None:
        values = headers.getlist(self.header)
        if self.header != "x-forwarded-for":
            return parse_ip(values[0]) if len(values) == 1 else None

        # Walk from the nearest hop. A client can supply addresses to its left.
        for value in reversed(values):
            for hop in reversed(value.split(",")):
                address = parse_ip(hop)
                if address is None or not self._is_trusted(address):
                    return address
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and (client := scope.get("client")) is not None:
            peer = parse_ip(client[0])
            if peer is not None and self._is_trusted(peer):
                headers = Headers(scope=scope)
                if (forwarded := self._forwarded_ip(headers)) is not None:
                    scope = {**scope, "client": (str(forwarded), 0)}
                scheme = headers.getlist("x-forwarded-proto")
                if scheme in (["http"], ["https"]):
                    scope = {**scope, "scheme": scheme[0]}
        await self.app(scope, receive, send)
