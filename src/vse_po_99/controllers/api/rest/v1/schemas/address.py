from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
)

from vse_po_99.controllers.api.rest.v1.schemas.common import RequestModel


class AddressRequest(RequestModel):
    """Структурированный адрес доставки."""

    city: str = Field("Тюмень", description="Город доставки.", examples=["Тюмень"])
    street: str = Field(description="Улица.", examples=["Пермякова"])
    house: str = Field(
        description="Номер дома с корпусом или литерой, если они есть.", examples=["7Б"]
    )
    apartment: str | None = Field(
        None, description="Квартира или офис.", examples=["12"]
    )
    entrance: str | None = Field(None, description="Номер подъезда.", examples=["2"])
    floor: str | None = Field(None, description="Этаж.", examples=["3"])
    intercom: str | None = Field(None, description="Инструкция для домофона.")


class SaveAddressRequest(AddressRequest):
    """Данные для создания или обновления сохранённого адреса."""

    preferred: bool = Field(False, description="Сделать адрес основным.")


class AddressResponse(BaseModel):
    """Сохранённый адрес текущего аккаунта."""

    id: UUID = Field(description="UUID адреса для редактирования и оформления заказа.")
    data: AddressRequest = Field(description="Компоненты сохранённого адреса.")
    preferred: bool = Field(description="Этот адрес выбран основным.")
