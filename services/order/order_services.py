from sqlalchemy import delete, select
from models.order_model import Order
from models.order_item_model import OrderItem
from models.cart_item_model import CartItem
from models.cart_model import Cart
from services.ebay.ebay_services import fetch_single_product
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from models.order_model import Order
import asyncio

async def create_order(db, user):

    # 1️⃣ Get cart
    cart = db.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()

    if not cart or not cart.items:
        raise Exception("Cart is empty")

    # 2️⃣ fetch eBay products
    tasks = [fetch_single_product(item.product_id) for item in cart.items]
    results = await asyncio.gather(*tasks)

    product_map = {
        res["itemId"]: res for res in results if res
    }

    # 3️⃣ Calculate total + create order
    total_amount = 0
    order = Order(user_id=user.id, total_amount=0)
    db.add(order)
    db.flush()  #  get order.id

    # 4️⃣ create order items（snapshot🔥）
    for item in cart.items:
        product = product_map.get(item.product_id)

        if not product:
            continue

        price = float(product.get("price", {}).get("value", 0))
        subtotal = price * item.quantity
        total_amount += subtotal

        db.add(OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            quantity=item.quantity,
            name=product.get("title"),
            price=price,
            image_url=product.get("image", {}).get("imageUrl")
        ))

    # 5️⃣ update total
    order.total_amount = total_amount

    db.execute(
        delete(CartItem).where(CartItem.cart_id == cart.id)
    )

    return {
        "order_id": order.id,
        "total_amount": total_amount
    }
    
def get_orders(db, user):
    orders = db.execute(
        select(Order)
        .where(Order.user_id == user.id)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
    ).scalars().all()

    return orders
