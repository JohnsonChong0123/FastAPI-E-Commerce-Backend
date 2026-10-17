import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from stripe import SignatureVerificationError

from core.config import settings
from core.deps import get_current_user
from models.user_model import User
from schemas.payment import (
    PaymentIntentRequest,
    PaymentIntentResponse,
    PaymentMethodResponse,
    SetupIntentRequest,
    SetupIntentResponse,
)
from services import payment_services

router = APIRouter()


@router.get("/payment-methods", response_model=list[PaymentMethodResponse])
def list_payment_methods(user: User = Depends(get_current_user)):
    return payment_services.list_payment_methods(user_id=str(user.id))


@router.post("/create-intent", response_model=PaymentIntentResponse)
def create_payment_intent(
    payload: PaymentIntentRequest,
    user: User = Depends(get_current_user),
):
    currency = (payload.currency or settings.STRIPE_CURRENCY).lower()
    return payment_services.create_payment_intent(
        amount=payload.amount,
        currency=currency,
        user_id=str(user.id),
        payment_method_id=payload.payment_method_id,
    )


@router.post("/create-setup-intent", response_model=SetupIntentResponse)
def create_setup_intent(
    payload: SetupIntentRequest,
    user: User = Depends(get_current_user),
):
    return payment_services.create_setup_intent(
        user_id=str(user.id),
        email=str(user.email),
        customer_id=payload.customer_id,
    )


@router.get(
    "/setup-intent/{setup_intent_id}",
    response_model=SetupIntentResponse,
)
def get_setup_intent(
    setup_intent_id: str,
    user: User = Depends(get_current_user),
):
    return payment_services.retrieve_setup_intent(
        setup_intent_id=setup_intent_id,
        user_id=str(user.id),
    )


@router.post("/webhook")
async def stripe_webhook(request: Request):
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Stripe webhook is not configured")

    payload = await request.body()
    signature = request.headers.get("stripe-signature")
    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, SignatureVerificationError) as exc:
        raise HTTPException(status_code=400, detail="Invalid Stripe webhook") from exc

    # Payment state belongs to the caller's payment system; no order is changed here.
    return {"received": True, "event_type": event.type}