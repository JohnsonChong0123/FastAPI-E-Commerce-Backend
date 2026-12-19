from fastapi import FastAPI
from core.exception_handler import register_exceptions
from models.base import Base
from routes import (
    auth_route,
    cart_route,
    order_route,
    payment_route,
    product_route,
    user_route,
    wishlist_route,
)
from database import engine

app = FastAPI()

@app.get("/test")
def test():
    return {"ok": True}

register_exceptions(app)

app.include_router(auth_route.router, prefix="/auth")
app.include_router(product_route.router, prefix="/product")
app.include_router(user_route.router, prefix="/user")
app.include_router(cart_route.router, prefix="/cart")
app.include_router(order_route.router, prefix="/orders", tags=["orders"])
app.include_router(payment_route.router, prefix="/payments", tags=["payments"])
app.include_router(wishlist_route.router, prefix="/wishlist")

Base.metadata.create_all(engine)