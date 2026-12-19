import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.jwt import create_access_token
from database import get_db
from main import app
from models.cart_item_model import CartItem
from models.cart_model import Cart
from models.order_item_model import OrderItem
from models.order_model import Order


CREATE_PATCH_PATH = "routes.order_route.order_services.create_order"
GET_PATCH_PATH = "routes.order_route.order_services.get_orders"

VALID_CREATE_RESPONSE = {
    "order_id": str(uuid.uuid4()),
    "total_amount": 249.97,
}


def auth_header(user_id) -> dict:
    """Builds a Bearer token for route tests."""
    token = create_access_token(str(user_id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def order_with_items(db_session, registered_user):
    """Persist an order with one order item for GET route tests."""
    order = Order(user_id=registered_user.id, total_amount=120.00)
    db_session.add(order)
    db_session.commit()

    item = OrderItem(
        order_id=order.id,
        product_id="v1|111|0",
        quantity=1,
        name="Wireless Headphones",
        price=120.00,
        image_url="https://example.com/img.jpg",
    )
    db_session.add(item)
    db_session.commit()
    db_session.refresh(order)
    return order


class TestCreateOrderRoute:

    @pytest.mark.asyncio
    async def test_create_order_returns_200(self, client, registered_user):
        """Successful order creation returns 200."""
        with patch(CREATE_PATCH_PATH, new_callable=AsyncMock) as mock_create:
            mock_create.return_value = VALID_CREATE_RESPONSE
            response = client.post(
                "/orders/add",
                headers=auth_header(registered_user.id),
            )
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_create_order_returns_payload(self, client, registered_user):
        """Route returns the service payload unchanged."""
        with patch(CREATE_PATCH_PATH, new_callable=AsyncMock) as mock_create:
            mock_create.return_value = VALID_CREATE_RESPONSE
            response = client.post(
                "/orders/add",
                headers=auth_header(registered_user.id),
            )
            assert response.json() == VALID_CREATE_RESPONSE

    @pytest.mark.asyncio
    async def test_create_order_calls_service_with_user_and_db(
        self, client, registered_user
    ):
        """Route passes the resolved DB session and current user to the service."""
        with patch(CREATE_PATCH_PATH, new_callable=AsyncMock) as mock_create:
            mock_create.return_value = VALID_CREATE_RESPONSE
            client.post("/orders/add", headers=auth_header(registered_user.id))
            assert mock_create.called
            call_args = mock_create.call_args[0]
            assert call_args[1].id == registered_user.id

    @pytest.mark.asyncio
    async def test_create_order_commits_on_success(self, client, registered_user):
        """Route commits the transaction after a successful order creation."""
        mock_db = MagicMock()

        def override_get_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch(CREATE_PATCH_PATH, new_callable=AsyncMock) as mock_create:
                mock_create.return_value = VALID_CREATE_RESPONSE
                client.post("/orders/add", headers=auth_header(registered_user.id))
                mock_db.commit.assert_called_once()
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_order_rolls_back_on_failure(self, client, registered_user):
        """Route rolls back when the service raises an error."""
        mock_db = MagicMock()

        def override_get_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch(CREATE_PATCH_PATH, new_callable=AsyncMock) as mock_create:
                mock_create.side_effect = Exception("boom")
                with pytest.raises(Exception, match="boom"):
                    client.post("/orders/add", headers=auth_header(registered_user.id))
                mock_db.rollback.assert_called_once()
        finally:
            app.dependency_overrides.clear()

    def test_create_order_without_token_returns_401(self, client):
        """Order creation requires authentication."""
        response = client.post("/orders/add")
        assert response.status_code == 401


class TestGetOrdersRoute:

    def test_get_orders_plural_path_returns_orders(
        self, client, registered_user, order_with_items
    ):
        """The plural path used by the frontend returns serialized orders."""
        response = client.get(
            "/orders",
            headers=auth_header(registered_user.id),
        )

        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["id"] == str(order_with_items.id)
        assert body[0]["items"][0]["price"] == 120.0
        assert body[0]["items"][0]["quantity"] == 1

    @pytest.mark.asyncio
    async def test_get_orders_returns_200(self, client, registered_user, order_with_items):
        """Authenticated GET request returns 200."""
        response = client.get(
            "/orders",
            headers=auth_header(registered_user.id),
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_orders_returns_list(self, client, registered_user, order_with_items):
        """Response body is a list of orders."""
        response = client.get(
            "/orders",
            headers=auth_header(registered_user.id),
        )
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_orders_returns_nested_items(
        self, client, registered_user, order_with_items
    ):
        """Nested order items are serialized in the response."""
        response = client.get(
            "/orders",
            headers=auth_header(registered_user.id),
        )
        body = response.json()
        assert len(body) == 1
        assert body[0]["total_amount"] == 120.0
        assert len(body[0]["items"]) == 1
        assert body[0]["items"][0]["product_id"] == "v1|111|0"
        assert body[0]["items"][0]["name"] == "Wireless Headphones"

    @pytest.mark.asyncio
    async def test_get_orders_passes_current_user_to_service(self, client, registered_user):
        """Route resolves the current user and forwards it to the service."""
        with patch(GET_PATCH_PATH) as mock_get:
            mock_get.return_value = []
            client.get("/orders", headers=auth_header(registered_user.id))
            assert mock_get.called
            assert mock_get.call_args[0][1].id == registered_user.id

    def test_get_orders_without_token_returns_401(self, client):
        """Order list requires authentication."""
        response = client.get("/orders")
        assert response.status_code == 401