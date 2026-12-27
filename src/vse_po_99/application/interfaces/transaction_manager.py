from typing import Protocol


class TransactionManager(Protocol):
    """Commits the unit of work opened for the current request.

    Structurally satisfied by SQLAlchemy's ``AsyncSession``, so the session
    is bound to this port directly (via dishka ``AnyOf``) with no wrapper.
    """

    async def rollback(self) -> None: ...

    async def commit(self) -> None: ...
