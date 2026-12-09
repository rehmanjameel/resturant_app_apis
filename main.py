
from contextlib import asynccontextmanager
from decimal import Decimal
import hashlib
import json

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from database import Base, engine, get_db, SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create test database tables.
    Base.metadata.create_all(bind=engine)

    # Insert demonstration products only when the database is empty.
    db = SessionLocal()
    try:
        if db.scalar(select(models.Product.id).limit(1)) is None:
            db.add_all([
                models.Product(
                    name="Test Roti",
                    price=Decimal("20.00"),
                    is_active=True
                ),
                models.Product(
                    name="Test Karahi",
                    price=Decimal("350.00"),
                    is_active=True
                ),
                models.Product(
                    name="Test Raita",
                    price=Decimal("30.00"),
                    is_active=True
                )
            ])
            db.commit()
    finally:
        db.close()

    yield


app = FastAPI(
    title="Restaurant Test API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- HEALTH ----------------

@app.get("/api/health")
def health():
    return {
        "success": True,
        "message": "Restaurant API is running",
        "mode": "TEST"
    }


# ---------------- PRODUCTS ----------------

@app.get(
    "/api/products",
    response_model=list[schemas.ProductResponse]
)
def get_products(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.Product)
        .where(models.Product.is_active == True)
        .order_by(models.Product.id)
    ).all()


@app.get("/api/menu-version")
def get_menu_version(db: Session = Depends(get_db)):
    products = db.scalars(
        select(models.Product)
        .where(models.Product.is_active == True)
        .order_by(models.Product.id)
    ).all()

    menu_data = [
        {
            "id": product.id,
            "name": product.name,
            "price": str(product.price),
            "is_active": product.is_active
        }
        for product in products
    ]

    serialized_data = json.dumps(
        menu_data,
        sort_keys=True
    )

    version = hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()

    return {"version": version}


@app.get(
    "/api/products/{product_id}",
    response_model=schemas.ProductResponse
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db)
):
    product = db.get(models.Product, product_id)

    if not product or not product.is_active:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# ---------------- CREATE ORDER ----------------

@app.post(
    "/api/orders",
    response_model=schemas.OrderResponse
)
def create_order(
    request: schemas.OrderCreate,
    db: Session = Depends(get_db)
):
    try:
        order_items = []
        order_total = Decimal("0.00")

        for requested_item in request.items:
            product = db.get(
                models.Product,
                requested_item.product_id
            )

            if not product or not product.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Product {requested_item.product_id} "
                        "is unavailable"
                    )
                )

            quantity = requested_item.quantity
            unit_price = Decimal(str(product.price))
            item_total = quantity * unit_price

            order_items.append(
                models.OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    quantity=quantity,
                    unit_price=unit_price,
                    total=item_total
                )
            )

            order_total += item_total

        order = models.RestaurantOrder(
            floor_name=request.floor_name,
            table_name=request.table_name,
            total=order_total,
            status="SAVED",
            items=order_items
        )

        db.add(order)
        db.commit()
        db.refresh(order)

        return order

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save order"
        )


# ---------------- GET ORDER ----------------

@app.get(
    "/api/orders/{order_id}",
    response_model=schemas.OrderResponse
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = db.execute(
        select(models.RestaurantOrder)
        .options(joinedload(models.RestaurantOrder.items))
        .where(models.RestaurantOrder.id == order_id)
    ).unique().scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# ---------------- RECEIPT PREVIEW ----------------

@app.get("/api/orders/{order_id}/receipt")
def get_receipt(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = db.execute(
        select(models.RestaurantOrder)
        .options(joinedload(models.RestaurantOrder.items))
        .where(models.RestaurantOrder.id == order_id)
    ).unique().scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order.id,
        "floor": order.floor_name,
        "table": order.table_name,
        "created_at": order.created_at,
        "items": [
            {
                "name": item.product_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total": item.total
            }
            for item in order.items
        ],
        "grand_total": order.total
    }
