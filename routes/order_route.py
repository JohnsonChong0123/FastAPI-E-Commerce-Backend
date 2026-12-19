from fastapi import APIRouter, Depends
from models.user_model import User
from schemas.order.order_response import OrderResponse
from services.order import order_services
from database import get_db
from core.deps import get_current_user
from sqlalchemy.orm import Session

router = APIRouter()

@router.post("/add")
async def create_order(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        result = await order_services.create_order(db, user)
        db.commit()
        return result

    except Exception:
        db.rollback()
        raise


@router.get("", response_model=list[OrderResponse])
def get_orders(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return order_services.get_orders(db, user)