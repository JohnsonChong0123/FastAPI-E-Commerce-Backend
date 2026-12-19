# models/order_item.py
import uuid
from sqlalchemy import UUID, VARCHAR, Column, String, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from models.base import Base


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    product_id = Column(VARCHAR(50), nullable=False) 
    quantity = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    image_url = Column(String, nullable=True)
    
    order = relationship("Order", back_populates="items")
