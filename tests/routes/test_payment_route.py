from unittest.mock import patch

from stripe import SignatureVerificationError

from core.config import settings
from core.jwt import create_access_token


LIST_PAYMENT_METHODS = "routes.payment_route.payment_services.list_payment_methods"
CREATE_PAYMENT_INTENT = "routes.payment_route.payment_services.create_payment_intent"
CREATE_SETUP_INTENT = "routes.payment_route.payment_services.create_setup_intent"
RETRIEVE_SETUP_INTENT = "routes.payment_route.payment_services.retrieve_setup_intent"
CONSTRUCT_EVENT = "routes.payment_route.stripe.Webhook.construct_event"

PAYMENT_METHOD = {
    "payment_method_id": "pm_123",
    "payment_method_brand": "visa",
    "payment_method_last4": "4242",
    "payment_method_exp_month": 12,
    "payment_method_exp_year": 2030,
}
PAYMENT_INTENT = {
    "payment_intent_id": "pi_123",
    "client_secret": "pi_secret_123",
    "amount": 1099,
    "currency": "usd",
    "status": "requires_payment_method",
}
SETUP_INTENT = {
    "setup_intent_id": "seti_123",
    "client_secret": "seti_secret_123",
    "customer_id": "cus_123",
    "status": "requires_payment_method",
    "payment_method_id": None,
    "payment_method_brand": None,
    "payment_method_last4": None,
    "payment_method_exp_month": None,
    "payment_method_exp_year": None,
}


def auth_header(user_id) -> dict[str, str]:
    token = create_access_token(str(user_id))
    return {"Authorization": f"Bearer {token}"}


class TestListPaymentMethodsRoute:
    def test_returns_payment_methods(self, client, registered_user):
        with patch(LIST_PAYMENT_METHODS, return_value=[PAYMENT_METHOD]) as mock_list:
            response = client.get(
                "/payments/payment-methods",
                headers=auth_header(registered_user.id),
            )

        assert response.status_code == 200
        assert response.json() == [PAYMENT_METHOD]
        mock_list.assert_called_once_with(user_id=str(registered_user.id))

    def test_requires_authentication(self, client):
        response = client.get("/payments/payment-methods")

        assert response.status_code == 401


class TestCreatePaymentIntentRoute:
    def test_uses_configured_currency_by_default(self, client, registered_user):
        with patch(CREATE_PAYMENT_INTENT, return_value=PAYMENT_INTENT) as mock_create:
            response = client.post(
                "/payments/create-intent",
                json={"amount": 1099},
                headers=auth_header(registered_user.id),
            )

        assert response.status_code == 200
        assert response.json() == PAYMENT_INTENT
        mock_create.assert_called_once_with(
            amount=1099,
            currency=settings.STRIPE_CURRENCY.lower(),
            user_id=str(registered_user.id),
            payment_method_id=None,
        )

    def test_normalizes_explicit_currency_and_forwards_payment_method(
        self, client, registered_user
    ):
        with patch(CREATE_PAYMENT_INTENT, return_value=PAYMENT_INTENT) as mock_create:
            response = client.post(
                "/payments/create-intent",
                json={
                    "amount": 1099,
                    "currency": "EUR",
                    "payment_method_id": "pm_123",
                },
                headers=auth_header(registered_user.id),
            )

        assert response.status_code == 200
        mock_create.assert_called_once_with(
            amount=1099,
            currency="eur",
            user_id=str(registered_user.id),
            payment_method_id="pm_123",
        )

    def test_rejects_invalid_request(self, client, registered_user):
        response = client.post(
            "/payments/create-intent",
            json={"amount": 0},
            headers=auth_header(registered_user.id),
        )

        assert response.status_code == 422


class TestSetupIntentRoutes:
    def test_create_setup_intent_forwards_user_data(self, client, registered_user):
        with patch(CREATE_SETUP_INTENT, return_value=SETUP_INTENT) as mock_create:
            response = client.post(
                "/payments/create-setup-intent",
                json={"customer_id": "cus_existing"},
                headers=auth_header(registered_user.id),
            )

        assert response.status_code == 200
        assert response.json() == SETUP_INTENT
        mock_create.assert_called_once_with(
            user_id=str(registered_user.id),
            email=registered_user.email,
            customer_id="cus_existing",
        )

    def test_get_setup_intent_forwards_id_and_user(self, client, registered_user):
        with patch(RETRIEVE_SETUP_INTENT, return_value=SETUP_INTENT) as mock_get:
            response = client.get(
                "/payments/setup-intent/seti_123",
                headers=auth_header(registered_user.id),
            )

        assert response.status_code == 200
        assert response.json() == SETUP_INTENT
        mock_get.assert_called_once_with(
            setup_intent_id="seti_123",
            user_id=str(registered_user.id),
        )

    def test_setup_intent_routes_require_authentication(self, client):
        assert client.post("/payments/create-setup-intent").status_code == 401
        assert client.get("/payments/setup-intent/seti_123").status_code == 401


class TestStripeWebhookRoute:
    def test_returns_503_when_webhook_is_not_configured(self, client, monkeypatch):
        monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", None)

        response = client.post("/payments/webhook", content=b"{}")

        assert response.status_code == 503
        assert response.json() == {"detail": "Stripe webhook is not configured"}

    def test_returns_400_for_invalid_signature(self, client, monkeypatch):
        monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test")
        with patch(
            CONSTRUCT_EVENT,
            side_effect=SignatureVerificationError("invalid", "sig_header"),
        ):
            response = client.post(
                "/payments/webhook",
                content=b"{}",
                headers={"stripe-signature": "invalid"},
            )

        assert response.status_code == 400
        assert response.json() == {"detail": "Invalid Stripe webhook"}

    def test_accepts_valid_webhook(self, client, monkeypatch):
        monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test")
        event = type("Event", (), {"type": "payment_intent.succeeded"})()
        with patch(CONSTRUCT_EVENT, return_value=event) as mock_construct:
            response = client.post(
                "/payments/webhook",
                content=b'{"type":"payment_intent.succeeded"}',
                headers={"stripe-signature": "valid"},
            )

        assert response.status_code == 200
        assert response.json() == {
            "received": True,
            "event_type": "payment_intent.succeeded",
        }
        mock_construct.assert_called_once_with(
            b'{"type":"payment_intent.succeeded"}',
            "valid",
            "whsec_test",
        )
