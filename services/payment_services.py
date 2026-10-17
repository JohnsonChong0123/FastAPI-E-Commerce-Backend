import stripe
from typing import Any

from core.config import settings
from exceptions.payment_exceptions import (
    CustomerOwnershipError,
    PaymentIntentCreationError,
    PaymentMethodInvalidError,
    PaymentMethodOwnershipError,
    PaymentMethodRetrievalError,
    PaymentMethodsRetrievalError,
    SetupIntentCreationError,
    SetupIntentNotFoundError,
    StripeCustomerNotConfiguredError,
    StripeNotConfiguredError,
    StripePaymentReturnUrlNotConfiguredError,
)


def _resource_value(resource: Any, key: str, default: Any = None) -> Any:
    if isinstance(resource, dict):
        return resource.get(key, default)
    return getattr(resource, key, default)


def _metadata_user_id(resource: Any) -> str | None:
    metadata = _resource_value(resource, "metadata", {})
    if not isinstance(metadata, dict):
        metadata = metadata.to_dict() if metadata else {}
    return metadata.get("user_id")


def _payment_method_summary(payment_method: Any) -> dict[str, Any]:
    card = _resource_value(payment_method, "card", {}) or {}
    return {
        "payment_method_id": _resource_value(payment_method, "id"),
        "payment_method_brand": _resource_value(card, "brand"),
        "payment_method_last4": _resource_value(card, "last4"),
        "payment_method_exp_month": _resource_value(card, "exp_month"),
        "payment_method_exp_year": _resource_value(card, "exp_year"),
    }


def _find_customer_for_user(user_id: str) -> Any | None:
    customers = stripe.Customer.search(
        query=f"metadata['user_id']:'{user_id}'",
        limit=1,
    )
    data = _resource_value(customers, "data", [])
    return data[0] if data else None


def _get_stripe_customer_id_for_user(user_id: str) -> str | None:
    customer = _find_customer_for_user(user_id)
    return _resource_value(customer, "id") if customer else None


def _retrieve_payment_method(payment_method_id: str) -> Any:
    try:
        return stripe.PaymentMethod.retrieve(payment_method_id)
    except stripe.StripeError as exc:
        raise PaymentMethodInvalidError from exc


def _retrieve_payment_method_summary(payment_method_id: Any) -> dict[str, Any] | None:
    if not payment_method_id:
        return None
    payment_method = (
        payment_method_id
        if not isinstance(payment_method_id, str)
        else _retrieve_payment_method(payment_method_id)
    )
    return _payment_method_summary(payment_method)


def create_payment_intent(
    amount: int,
    currency: str,
    user_id: str,
    payment_method_id: str | None = None,
):
    if not settings.STRIPE_SECRET_KEY:
        raise StripeNotConfiguredError

    stripe.api_key = settings.STRIPE_SECRET_KEY
    payment_intent_params: dict[str, Any] = {
        "amount": amount,
        "currency": currency,
        "automatic_payment_methods": {"enabled": True},
        "metadata": {"user_id": user_id},
    }

    if payment_method_id:
        if not settings.STRIPE_PAYMENT_RETURN_URL:
            raise StripePaymentReturnUrlNotConfiguredError

        payment_method = _retrieve_payment_method(payment_method_id)
        customer_id = _get_stripe_customer_id_for_user(user_id)
        if not customer_id:
            raise StripeCustomerNotConfiguredError

        payment_method_customer = _resource_value(payment_method, "customer")
        if payment_method_customer != customer_id:
            raise PaymentMethodOwnershipError

        payment_intent_params.update(
            {
                "customer": customer_id,
                "payment_method": payment_method_id,
                "confirm": True,
                "return_url": settings.STRIPE_PAYMENT_RETURN_URL,
            }
        )

    try:
        payment_intent = stripe.PaymentIntent.create(**payment_intent_params)
    except stripe.StripeError as exc:
        raise PaymentIntentCreationError from exc

    return {
        "payment_intent_id": payment_intent.id,
        "client_secret": payment_intent.client_secret,
        "amount": amount,
        "currency": currency,
        "status": payment_intent.status,
    }


def create_setup_intent(user_id: str, email: str, customer_id: str | None = None):
    if not settings.STRIPE_SECRET_KEY:
        raise StripeNotConfiguredError

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        if customer_id:
            customer = stripe.Customer.retrieve(customer_id)
            if _metadata_user_id(customer) != user_id:
                raise CustomerOwnershipError
        else:
            customer = _find_customer_for_user(user_id)
            if not customer:
                customer = stripe.Customer.create(
                    email=email,
                    metadata={"user_id": user_id},
                )
            customer_id = customer.id

        setup_intent = stripe.SetupIntent.create(
            customer=customer_id,
            usage="off_session",
            automatic_payment_methods={"enabled": True},
            metadata={"user_id": user_id},
        )
    except stripe.StripeError as exc:
        raise SetupIntentCreationError from exc

    return {
        "setup_intent_id": setup_intent.id,
        "client_secret": setup_intent.client_secret,
        "customer_id": customer_id,
        "status": setup_intent.status,
        "payment_method_id": setup_intent.payment_method,
        **(_retrieve_payment_method_summary(setup_intent.payment_method) or {}),
    }


def retrieve_setup_intent(setup_intent_id: str, user_id: str):
    if not settings.STRIPE_SECRET_KEY:
        raise StripeNotConfiguredError

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        setup_intent = stripe.SetupIntent.retrieve(setup_intent_id)
    except stripe.StripeError as exc:
        raise SetupIntentNotFoundError from exc

    if _metadata_user_id(setup_intent) != user_id:
        raise SetupIntentNotFoundError

    try:
        payment_method = _retrieve_payment_method_summary(
            _resource_value(setup_intent, "payment_method")
        )
    except stripe.StripeError as exc:
        raise PaymentMethodRetrievalError from exc
    return {
        "setup_intent_id": _resource_value(setup_intent, "id"),
        "client_secret": _resource_value(setup_intent, "client_secret"),
        "customer_id": _resource_value(setup_intent, "customer"),
        "status": _resource_value(setup_intent, "status"),
        "payment_method_id": _resource_value(setup_intent, "payment_method"),
        **(payment_method or {}),
    }


def list_payment_methods(user_id: str) -> list[dict[str, Any]]:
    if not settings.STRIPE_SECRET_KEY:
        raise StripeNotConfiguredError

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        customer = _find_customer_for_user(user_id)
        if not customer:
            return []
        payment_methods = stripe.PaymentMethod.list(
            customer=_resource_value(customer, "id"),
            type="card",
        )
    except stripe.StripeError as exc:
        raise PaymentMethodsRetrievalError from exc

    return [
        _payment_method_summary(payment_method)
        for payment_method in _resource_value(payment_methods, "data", [])
    ]