import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from models.order_item_model import OrderItem
from models.order_model import Order


# ==============================================================================
# FIXTURES
# ==============================================================================


@pytest.fixture
def order_payload() -> dict:
    """Minimal valid order payload."""
    return {
        "user_id": uuid.uuid4(),
        "total_amount": 199.99,
    }


# ==============================================================================
# INSTANTIATION
# ==============================================================================


class TestOrderInstantiation:

    def test_basic_fields(self, order_payload):
        """Order can be created with required fields."""
        order = Order(**order_payload)
        assert order.user_id == order_payload["user_id"]
        assert order.total_amount == order_payload["total_amount"]

    def test_tablename(self):
        """Model maps to the correct table."""
        assert Order.__tablename__ == "orders"

    def test_id_can_be_assigned_explicitly(self, order_payload):
        """Order ID can be set manually when needed."""
        custom_id = uuid.uuid4()
        order = Order(id=custom_id, **order_payload)
        assert order.id == custom_id


# ==============================================================================
# DB - PERSISTENCE & DEFAULTS
# ==============================================================================


class TestOrderPersistence:

    def test_order_persists_and_is_retrievable(self, db_session, registered_user):
        """An Order can be saved and queried back from the database."""
        order = Order(user_id=registered_user.id, total_amount=149.50)
        db_session.add(order)
        db_session.commit()

        fetched = db_session.query(Order).filter_by(user_id=registered_user.id).first()
        assert fetched is not None
        assert fetched.total_amount == 149.50

    def test_id_is_uuid_after_commit(self, db_session, registered_user):
        """Order ID is generated as a UUID after persistence."""
        order = Order(user_id=registered_user.id, total_amount=89.00)
        db_session.add(order)
        db_session.commit()

        assert isinstance(order.id, uuid.UUID)

    def test_created_at_auto_populated(self, db_session, registered_user):
        """created_at is set automatically when the order is inserted."""
        order = Order(user_id=registered_user.id, total_amount=89.00)
        db_session.add(order)
        db_session.commit()
        db_session.refresh(order)

        assert order.created_at is not None

    def test_is_visible_defaults_to_true(self, db_session, registered_user):
        """Orders default to visible unless explicitly hidden."""
        order = Order(user_id=registered_user.id, total_amount=89.00)
        db_session.add(order)
        db_session.commit()
        db_session.refresh(order)

        assert order.is_visible is True


# ==============================================================================
# DB - CONSTRAINTS
# ==============================================================================


class TestOrderConstraints:

    @pytest.mark.parametrize("field", ["user_id", "total_amount"])
    def test_required_field_cannot_be_null(self, db_session, registered_user, field):
        """Required order fields cannot be null in the database."""
        order_kwargs = {
            "user_id": registered_user.id,
            "total_amount": 99.99,
        }
        order_kwargs[field] = None

        db_session.add(Order(**order_kwargs))
        with pytest.raises(IntegrityError):
            db_session.commit()


# ==============================================================================
# RELATIONSHIPS
# ==============================================================================


class TestOrderRelationships:

    def test_order_items_defaults_to_empty_list(self, db_session, registered_user):
        """A new order starts with no associated items."""
        order = Order(user_id=registered_user.id, total_amount=120.00)
        db_session.add(order)
        db_session.commit()
        db_session.refresh(order)

        assert order.items == []

    def test_order_can_have_items(self, db_session, registered_user):
        """Order.items returns related OrderItem rows."""
        order = Order(user_id=registered_user.id, total_amount=120.00)
        db_session.add(order)
        db_session.commit()
        db_session.refresh(order)

        item = OrderItem(
            order_id=order.id,
            product_id="PROD-001",
            quantity=2,
            name="Test Product",
            price=60.00,
        )
        db_session.add(item)
        db_session.commit()
        db_session.refresh(order)

        assert len(order.items) == 1
        assert order.items[0].id == item.id
        assert order.items[0].name == "Test Product"

    def test_deleting_order_cascades_to_items(self, db_session, registered_user):
        """Deleting an order removes its order items because of cascade settings."""
        order = Order(user_id=registered_user.id, total_amount=120.00)
        db_session.add(order)
        db_session.commit()

        item = OrderItem(
            order_id=order.id,
            product_id="PROD-001",
            quantity=1,
            name="Test Product",
            price=120.00,
        )
        db_session.add(item)
        db_session.commit()

        db_session.delete(order)
        db_session.commit()

        remaining_item = db_session.query(OrderItem).filter_by(id=item.id).first()
        assert remaining_item is None