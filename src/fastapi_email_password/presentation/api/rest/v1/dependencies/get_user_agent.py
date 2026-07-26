from fastapi import Request


def get_user_agent(request: Request) -> str:
    return request.headers.get("User-Agent") or ""
