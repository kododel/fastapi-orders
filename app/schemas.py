from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models import OrderStatus


class OrderCreate(BaseModel):
    client_name: str = Field(min_length=2, max_length=120, examples=["Анна"])
    contact: str = Field(min_length=3, max_length=200, examples=["@anna"])
    description: str = Field(
        min_length=5,
        max_length=5000,
        examples=["Нужен Telegram-бот для записи клиентов"],
    )
    amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    source: str = Field(default="site", max_length=40, examples=["telegram"])


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    public_id: str
    client_name: str
    contact: str
    description: str
    amount: Decimal
    source: str
    status: OrderStatus
    created_at: datetime
    updated_at: datetime


class OrderList(BaseModel):
    items: list[OrderOut]
    total: int
    limit: int
    offset: int


class Stats(BaseModel):
    total: int
    by_status: dict[str, int]
    total_amount: Decimal
