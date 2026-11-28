
from fastapi import APIRouter, Depends
from sqlalchemy.orm import joinedload

from app.database import SessionLocal
from app.models.order import Order
from app.schemas.order import OrderCreate, OrderResponse
from app.services.order_service import create_order
from app.api.profile import get_current_user


router = APIRouter(prefix="/api/orders", tags=["Orders"])


# Create order for authenticated user
@router.post("", response_model=OrderResponse)
def place_order(
    order_data: OrderCreate,
    current_user=Depends(get_current_user)
):
    return create_order(
        order_data,
        user_id=current_user.id
    )


# Authenticated user's order history
@router.get("/my-orders", response_model=list[OrderResponse])
def get_my_orders(current_user=Depends(get_current_user)):
    db = SessionLocal()

    try:
        orders = (
            db.query(Order)
            .options(joinedload(Order.items))
            .filter(Order.user_id == current_user.id)
            .order_by(Order.created_at.desc())
            .all()
        )

        return [
            OrderResponse.model_validate(order)
            for order in orders
        ]

    finally:
        db.close()


# Legacy customer_key-based order history
@router.get("/{customer_key}", response_model=list[OrderResponse])
def get_customer_orders(customer_key: str):
    db = SessionLocal()

    try:
        orders = (
            db.query(Order)
            .options(joinedload(Order.items))
            .filter(Order.customer_key == customer_key)
            .order_by(Order.created_at.desc())
            .all()
        )

        return [
            OrderResponse.model_validate(order)
            for order in orders
        ]

    finally:
        db.close()
