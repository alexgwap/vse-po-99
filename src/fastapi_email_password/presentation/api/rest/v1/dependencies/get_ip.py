from fastapi import Request


def get_ip(request: Request):
    return request.headers.get("host")
