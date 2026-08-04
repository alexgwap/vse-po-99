from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.infrastructure.auth.session.models import SessionData


class SessionMapper:
    def to_dto(self, data: SessionData) -> SessionDto:
        return SessionDto(
            session_id=data.session_id,
            user_id=data.user_id,
            email=data.email,
            user_agent=data.user_agent,
        )
