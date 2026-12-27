from pydantic import BaseModel


class SessionData(BaseModel):
    """Redis storage model for a session; mapped to ``SessionDto`` at the port."""

    session_id: str
    user_id: str
    email: str
    user_agent: str
    access_version: int = 0
