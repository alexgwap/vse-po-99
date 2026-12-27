from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Параметры постраничного чтения."""

    limit: int = Field(
        default=10, ge=1, le=100, description="Максимальное число записей на странице."
    )
    offset: int = Field(
        default=0,
        ge=0,
        description="Число записей, пропускаемых с начала отсортированной выборки.",
    )
