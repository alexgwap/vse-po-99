from fastapi.responses import JSONResponse
from starlette.datastructures import Headers


class OriginGuard:
    def __init__(self, app, allowed_origins: list[str]):
        self._allowed_origins = frozenset(allowed_origins)
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            origins = Headers(scope=scope).getlist("origin")
            safe_method = scope["method"] in {"GET", "HEAD", "OPTIONS"}
            if origins and (
                len(origins) != 1
                or not origins[0]
                or (not safe_method and origins[0] not in self._allowed_origins)
            ):
                await JSONResponse({"detail": "origin_denied"}, status_code=403)(
                    scope, receive, send
                )
                return
        await self.app(scope, receive, send)
