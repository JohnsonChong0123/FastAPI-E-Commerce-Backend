from pydantic import BaseModel, Field


class PaymentIntentRequest(BaseModel):
    # Stripe expects the smallest currency unit, e.g. 1099 = $10.99.
    amount: int = Field(gt=0, le=10_000_000)
    currency: str | None = Field(default=None, min_length=3, max_length=3, pattern=r"^[a-zA-Z]{3}$")
    payment_method_id: str | None = Field(default=None, min_length=1)


class PaymentIntentResponse(BaseModel):
    payment_intent_id: str
    client_secret: str
    amount: int
    currency: str
    status: str


class SetupIntentRequest(BaseModel):
    customer_id: str | None = Field(default=None, min_length=1)


class SetupIntentResponse(BaseModel):
    setup_intent_id: str
    client_secret: str
    customer_id: str
    status: str
    payment_method_id: str | None = None
    payment_method_brand: str | None = None
    payment_method_last4: str | None = None
    payment_method_exp_month: int | None = None
    payment_method_exp_year: int | None = None


class PaymentMethodResponse(BaseModel):
    payment_method_id: str
    payment_method_brand: str | None = None
    payment_method_last4: str | None = None
    payment_method_exp_month: int | None = None
    payment_method_exp_year: int | None = None