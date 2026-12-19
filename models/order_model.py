# models/order.py
import uuid
from sqlalchemy import (
    UUID, Column, ForeignKey, DateTime, Boolean, Float
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base

class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)   
    total_amount = Column(Float, nullable=False)
    is_visible = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )
