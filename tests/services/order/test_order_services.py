import pytest
from unittest.mock import AsyncMock, patch

from models.cart_item_model import CartItem
from models.cart_model import Cart
from models.order_item_model import OrderItem
from models.order_model import Order
from services.order.order_services import create_order, get_orders


PATCH_PATH = "services.order.order_services.fetch_single_product"

MOCK_EBAY_PRODUCT_1 = {
    "itemId": "v1|111|0",
    "title": "Wireless Headphones",
    "price": {"value": "99.99"},
    "image": {"imageUrl": "https://example.com/img1.jpg"},
}

MOCK_EBAY_PRODUCT_2 = {
    "itemId": "v1|222|0",
    "title": "Bluetooth Speaker",
    "price": {"value": "49.99"},
    "image": {"imageUrl": "https://example.com/img2.jpg"},
}


@pytest.fixture
def user_cart(db_session, registered_user):
    """Creates a cart for the registered user."""
    cart = Cart(user_id=registered_user.id)
    db_session.add(cart)
    db_session.commit()
    db_session.refresh(cart)
    return cart


@pytest.fixture
def user_cart_with_items(db_session, user_cart):
    """Creates a cart with two items for order creation tests."""
    item1 = CartItem(cart_id=user_cart.id, product_id="v1|111|0", quantity=2)
    item2 = CartItem(cart_id=user_cart.id, product_id="v1|222|0", quantity=1)
    db_session.add_all([item1, item2])
    db_session.commit()
    db_session.refresh(user_cart)
    return user_cart


class TestCreateOrderService:

    @pytest.mark.asyncio
    async def test_create_order_creates_order_and_items(
        self, db_session, registered_user, user_cart_with_items
    ):
        """Order creation snapshots cart items and clears the cart."""
        with patch(PATCH_PATH, new_callable=AsyncMock) as mock_fetch:
            mock_fetch.side_effect = [MOCK_EBAY_PRODUCT_1, MOCK_EBAY_PRODUCT_2]

            result = await create_order(db_session, registered_user)

        assert "order_id" in result
        assert result["total_amount"] == pytest.approx(249.97)

        order = db_session.query(Order).filter_by(id=result["order_id"]).first()
        assert order is not None
        assert order.total_amount == pytest.approx(249.97)
        assert len(order.items) == 2

        first_item = next(item for item in order.items if item.product_id == "v1|111|0")
        second_item = next(item for item in order.items if item.product_id == "v1|222|0")
        assert first_item.name == "Wireless Headphones"
        assert first_item.price == pytest.approx(99.99)
        assert first_item.quantity == 2
        assert first_item.image_url == "https://example.com/img1.jpg"
        assert second_item.name == "Bluetooth Speaker"
        assert second_item.price == pytest.approx(49.99)
        assert second_item.quantity == 1

        assert db_session.query(CartItem).filter_by(cart_id=user_cart_with_items.id).count() == 0

    @pytest.mark.asyncio
    async def test_create_order_raises_when_cart_is_empty(self, db_session, registered_user):
        """Empty carts are rejected before any order is created."""
        with pytest.raises(Exception, match="Cart is empty"):
            await create_order(db_session, registered_user)


class TestGetOrdersService:

    def test_get_orders_returns_orders_with_items(self, db_session, registered_user):
        """get_orders returns ORM orders with loaded item snapshots."""
        order = Order(user_id=registered_user.id, total_amount=120.00)
        db_session.add(order)
        db_session.commit()

        db_session.add(
            OrderItem(
                order_id=order.id,
                product_id="v1|111|0",
                quantity=1,
                name="Wireless Headphones",
                price=120.00,
                image_url="https://example.com/img.jpg",
            )
        )
        db_session.commit()

        orders = get_orders(db_session, registered_user)

        assert len(orders) == 1
        assert orders[0].id == order.id
        assert orders[0].items[0].product_id == "v1|111|0"