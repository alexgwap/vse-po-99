from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.dto.session import SessionDto

if TYPE_CHECKING:
    from vse_po_99.infrastructure.auth.session.models import SessionData


class SessionMapper:
    def to_dto(self, data: SessionData) -> SessionDto:
        return SessionDto(
            session_id=data.session_id,
            user_id=data.user_id,
            email=data.email,
            user_agent=data.user_agent,
            access_version=data.access_version,
        )
