from pydantic import BaseModel
from uuid import UUID
from typing import List


class OrderItemResponse(BaseModel):
    product_id: str
    name: str
    price: float
    quantity: int
    image_url: str | None


class OrderResponse(BaseModel):
    id: UUID
    total_amount: float
    items: List[OrderItemResponse]

    class Config:
        from_attributes = True