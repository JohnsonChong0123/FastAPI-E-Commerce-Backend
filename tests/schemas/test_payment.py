import pytest
from pydantic import ValidationError

from schemas.payment import (
    PaymentIntentRequest,
    PaymentIntentResponse,
    PaymentMethodResponse,
    SetupIntentRequest,
    SetupIntentResponse,
)


class TestPaymentIntentRequest:
    def test_accepts_valid_payload(self):
        payload = PaymentIntentRequest(
            amount=1099,
            currency="USD",
            payment_method_id="pm_card_visa",
        )

        assert payload.amount == 1099
        assert payload.currency == "USD"
        assert payload.payment_method_id == "pm_card_visa"

    def test_optional_fields_default_to_none(self):
        payload = PaymentIntentRequest(amount=1099)

        assert payload.currency is None
        assert payload.payment_method_id is None

    @pytest.mark.parametrize("amount", [0, -1, 10_000_001])
    def test_rejects_amount_outside_allowed_range(self, amount):
        with pytest.raises(ValidationError):
            PaymentIntentRequest(amount=amount)

    @pytest.mark.parametrize("currency", ["US", "USDT", "u$d", ""])
    def test_rejects_invalid_currency(self, currency):
        with pytest.raises(ValidationError):
            PaymentIntentRequest(amount=1099, currency=currency)

    def test_rejects_empty_payment_method_id(self):
        with pytest.raises(ValidationError):
            PaymentIntentRequest(amount=1099, payment_method_id="")


class TestSetupIntentRequest:
    def test_accepts_missing_customer_id(self):
        payload = SetupIntentRequest()

        assert payload.customer_id is None

    def test_rejects_empty_customer_id(self):
        with pytest.raises(ValidationError):
            SetupIntentRequest(customer_id="")


class TestPaymentResponses:
    def test_payment_intent_response_contains_required_fields(self):
        response = PaymentIntentResponse(
            payment_intent_id="pi_123",
            client_secret="secret_123",
            amount=1099,
            currency="usd",
            status="requires_payment_method",
        )

        assert response.model_dump() == {
            "payment_intent_id": "pi_123",
            "client_secret": "secret_123",
            "amount": 1099,
            "currency": "usd",
            "status": "requires_payment_method",
        }

    def test_setup_intent_response_allows_missing_payment_method_details(self):
        response = SetupIntentResponse(
            setup_intent_id="seti_123",
            client_secret="secret_123",
            customer_id="cus_123",
            status="requires_payment_method",
        )

        assert response.payment_method_id is None
        assert response.payment_method_brand is None
        assert response.payment_method_last4 is None

    def test_payment_method_response_allows_missing_card_details(self):
        response = PaymentMethodResponse(payment_method_id="pm_123")

        assert response.model_dump() == {
            "payment_method_id": "pm_123",
            "payment_method_brand": None,
            "payment_method_last4": None,
            "payment_method_exp_month": None,
            "payment_method_exp_year": None,
        }
