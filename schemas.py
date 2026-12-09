from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal
from datetime import datetime


class ProductResponse(BaseModel):
    id: int
    name: str
    price: Decimal
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: Decimal = Field(gt=0)


class OrderCreate(BaseModel):
    floor_name: str
    table_name: str
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: Decimal
    unit_price: Decimal
    total: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: int
    floor_name: str
    table_name: str
    total: Decimal
    status: str
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)