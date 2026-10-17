from types import SimpleNamespace
from unittest.mock import patch

import pytest
import stripe

from exceptions.payment_exceptions import (
    CustomerOwnershipError,
    PaymentMethodInvalidError,
    PaymentMethodOwnershipError,
    StripeCustomerNotConfiguredError,
    StripePaymentReturnUrlNotConfiguredError,
    SetupIntentNotFoundError,
)
from services.payment_services import (
    create_payment_intent,
    create_setup_intent,
    list_payment_methods,
    retrieve_setup_intent,
)


@pytest.fixture
def stripe_settings():
    with (
        patch("services.payment_services.settings.STRIPE_SECRET_KEY", "sk_test"),
        patch(
            "services.payment_services.settings.STRIPE_PAYMENT_RETURN_URL",
            "https://example.com/payment/return",
        ),
    ):
        yield


def test_create_setup_intent_creates_customer_and_setup_intent(stripe_settings):
    customer = SimpleNamespace(id="cus_123")
    setup_intent = SimpleNamespace(
        id="seti_123",
        client_secret="seti_secret",
        status="requires_payment_method",
        payment_method=None,
    )

    with (
        patch("services.payment_services.stripe.Customer.create", return_value=customer) as create_customer,
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": []},
        ),
        patch(
            "services.payment_services.stripe.SetupIntent.create",
            return_value=setup_intent,
        ) as create_intent,
    ):
        result = create_setup_intent("user_123", "john@example.com")

    create_customer.assert_called_once_with(
        email="john@example.com",
        metadata={"user_id": "user_123"},
    )
    create_intent.assert_called_once_with(
        customer="cus_123",
        usage="off_session",
        automatic_payment_methods={"enabled": True},
        metadata={"user_id": "user_123"},
    )
    assert result["setup_intent_id"] == "seti_123"
    assert result["customer_id"] == "cus_123"


def test_create_payment_intent_attaches_owned_payment_method(stripe_settings):
    payment_intent = SimpleNamespace(
        id="pi_123",
        client_secret="pi_secret",
        status="succeeded",
    )

    with (
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": [{"id": "cus_123"}]},
        ),
        patch(
            "services.payment_services.stripe.PaymentMethod.retrieve",
            return_value={"id": "pm_123", "customer": "cus_123"},
        ),
        patch(
            "services.payment_services.stripe.PaymentIntent.create",
            return_value=payment_intent,
        ) as create_intent,
    ):
        result = create_payment_intent(1099, "usd", "user_123", "pm_123")

    create_intent.assert_called_once_with(
        amount=1099,
        currency="usd",
        automatic_payment_methods={"enabled": True},
        metadata={"user_id": "user_123"},
        customer="cus_123",
        payment_method="pm_123",
        confirm=True,
        return_url="https://example.com/payment/return",
    )
    assert result["payment_intent_id"] == "pi_123"
    assert result["status"] == "succeeded"


def test_create_payment_intent_without_payment_method_leaves_confirmation_to_payment_sheet(
    stripe_settings,
):
    payment_intent = SimpleNamespace(
        id="pi_123",
        client_secret="pi_secret",
        status="requires_payment_method",
    )

    with patch(
        "services.payment_services.stripe.PaymentIntent.create",
        return_value=payment_intent,
    ) as create_intent:
        result = create_payment_intent(1099, "usd", "user_123")

    create_intent.assert_called_once_with(
        amount=1099,
        currency="usd",
        automatic_payment_methods={"enabled": True},
        metadata={"user_id": "user_123"},
    )
    assert result["status"] == "requires_payment_method"


def test_create_payment_intent_returns_requires_action_status(stripe_settings):
    payment_intent = SimpleNamespace(
        id="pi_123",
        client_secret="pi_secret",
        status="requires_action",
    )

    with (
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": [{"id": "cus_123"}]},
        ),
        patch(
            "services.payment_services.stripe.PaymentMethod.retrieve",
            return_value={"id": "pm_123", "customer": "cus_123"},
        ),
        patch(
            "services.payment_services.stripe.PaymentIntent.create",
            return_value=payment_intent,
        ),
    ):
        result = create_payment_intent(1099, "usd", "user_123", "pm_123")

    assert result["status"] == "requires_action"
    assert result["client_secret"] == "pi_secret"


def test_create_payment_intent_requires_return_url_for_saved_payment_method(
    stripe_settings,
):
    with (
        patch(
            "services.payment_services.settings.STRIPE_PAYMENT_RETURN_URL",
            "",
        ),
        patch("services.payment_services.stripe.PaymentIntent.create") as create_intent,
    ):
        with pytest.raises(StripePaymentReturnUrlNotConfiguredError):
            create_payment_intent(1099, "usd", "user_123", "pm_123")

    create_intent.assert_not_called()


def test_create_payment_intent_rejects_payment_method_owned_by_another_user(
    stripe_settings,
):
    with (
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": [{"id": "cus_123"}]},
        ),
        patch(
            "services.payment_services.stripe.PaymentMethod.retrieve",
            return_value={"id": "pm_123", "customer": "cus_other"},
        ),
    ):
        with pytest.raises(PaymentMethodOwnershipError):
            create_payment_intent(1099, "usd", "user_123", "pm_123")


def test_create_payment_intent_requires_customer_for_payment_method(stripe_settings):
    with (
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": []},
        ),
        patch(
            "services.payment_services.stripe.PaymentMethod.retrieve",
            return_value={"id": "pm_123", "customer": "cus_123"},
        ),
    ):
        with pytest.raises(StripeCustomerNotConfiguredError):
            create_payment_intent(1099, "usd", "user_123", "pm_123")


def test_create_payment_intent_rejects_invalid_payment_method(stripe_settings):
    with patch(
        "services.payment_services.stripe.PaymentMethod.retrieve",
        side_effect=stripe.error.InvalidRequestError("invalid", "id"),
    ):
        with pytest.raises(PaymentMethodInvalidError):
            create_payment_intent(1099, "usd", "user_123", "pm_invalid")


def test_create_setup_intent_rejects_customer_owned_by_another_user(stripe_settings):
    customer = {"id": "cus_123", "metadata": {"user_id": "other_user"}}

    with patch(
        "services.payment_services.stripe.Customer.retrieve",
        return_value=customer,
    ):
        with pytest.raises(CustomerOwnershipError):
            create_setup_intent("user_123", "john@example.com", "cus_123")



def test_create_setup_intent_accepts_stripe_customer_metadata(stripe_settings):
    customer = stripe.StripeObject.construct_from(
        {"id": "cus_123", "metadata": {"user_id": "user_123"}}, "cus_123"
    )
    setup_intent = SimpleNamespace(
        id="seti_123",
        client_secret="seti_secret",
        status="requires_payment_method",
        payment_method=None,
    )

    with (
        patch("services.payment_services.stripe.Customer.retrieve", return_value=customer),
        patch("services.payment_services.stripe.SetupIntent.create", return_value=setup_intent),
    ):
        result = create_setup_intent("user_123", "john@example.com", "cus_123")

    assert result["setup_intent_id"] == "seti_123"


def test_retrieve_setup_intent_returns_status_for_owner(stripe_settings):
    setup_intent = {
        "id": "seti_123",
        "client_secret": "seti_secret",
        "customer": "cus_123",
        "status": "succeeded",
        "payment_method": "pm_123",
        "metadata": {"user_id": "user_123"},
    }

    with patch(
        "services.payment_services.stripe.SetupIntent.retrieve",
        return_value=setup_intent,
    ), patch(
        "services.payment_services.stripe.PaymentMethod.retrieve",
        return_value={
            "id": "pm_123",
            "card": {
                "brand": "visa",
                "last4": "4242",
                "exp_month": 12,
                "exp_year": 2027,
            },
        },
    ):
        result = retrieve_setup_intent("seti_123", "user_123")

    assert result["status"] == "succeeded"
    assert result["payment_method_id"] == "pm_123"
    assert result["payment_method_brand"] == "visa"
    assert result["payment_method_last4"] == "4242"
    assert result["payment_method_exp_month"] == 12
    assert result["payment_method_exp_year"] == 2027


def test_retrieve_setup_intent_accepts_stripe_metadata(stripe_settings):
    setup_intent = stripe.StripeObject.construct_from(
        {
            "id": "seti_123",
            "client_secret": "seti_secret",
            "customer": "cus_123",
            "status": "succeeded",
            "payment_method": "pm_123",
            "metadata": {"user_id": "user_123"},
        },
        "seti_123",
    )

    with patch(
        "services.payment_services.stripe.SetupIntent.retrieve",
        return_value=setup_intent,
    ), patch(
        "services.payment_services.stripe.PaymentMethod.retrieve",
        return_value={
            "id": "pm_123",
            "card": {
                "brand": "visa",
                "last4": "4242",
                "exp_month": 12,
                "exp_year": 2027,
            },
        },
    ):
        result = retrieve_setup_intent("seti_123", "user_123")

    assert result["status"] == "succeeded"


def test_list_payment_methods_returns_safe_card_summary(stripe_settings):
    customer = {"id": "cus_123"}
    payment_methods = {
        "data": [
            {
                "id": "pm_123",
                "card": {
                    "brand": "visa",
                    "last4": "4242",
                    "exp_month": 12,
                    "exp_year": 2027,
                },
            }
        ]
    }

    with (
        patch(
            "services.payment_services.stripe.Customer.search",
            return_value={"data": [customer]},
        ),
        patch(
            "services.payment_services.stripe.PaymentMethod.list",
            return_value=payment_methods,
        ) as list_methods,
    ):
        result = list_payment_methods("user_123")

    list_methods.assert_called_once_with(customer="cus_123", type="card")
    assert result == [
        {
            "payment_method_id": "pm_123",
            "payment_method_brand": "visa",
            "payment_method_last4": "4242",
            "payment_method_exp_month": 12,
            "payment_method_exp_year": 2027,
        }
    ]


def test_retrieve_setup_intent_hides_another_users_intent(stripe_settings):
    setup_intent = {
        "id": "seti_123",
        "metadata": {"user_id": "other_user"},
    }

    with patch(
        "services.payment_services.stripe.SetupIntent.retrieve",
        return_value=setup_intent,
    ):
        with pytest.raises(SetupIntentNotFoundError):
            retrieve_setup_intent("seti_123", "user_123")
