from sqlalchemy import (
    Column, Integer, String, Boolean, Numeric,
    ForeignKey, DateTime
)
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    is_active = Column(Boolean, default=True)


class RestaurantOrder(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    floor_name = Column(String(100), nullable=False)
    table_name = Column(String(100), nullable=False)
    total = Column(Numeric(12, 2), nullable=False)
    status = Column(String(30), default="SAVED")
    created_at = Column(DateTime, default=datetime.now)

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    product_id = Column(Integer, nullable=False)
    product_name = Column(String(150), nullable=False)
    quantity = Column(Numeric(10, 2), nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total = Column(Numeric(12, 2), nullable=False)

    order = relationship(
        "RestaurantOrder",
        back_populates="items"
    )