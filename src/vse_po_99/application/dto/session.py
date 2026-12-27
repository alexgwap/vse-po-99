from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionDto:
    session_id: str
    user_id: str
    email: str
    user_agent: str
    access_version: int = 0
