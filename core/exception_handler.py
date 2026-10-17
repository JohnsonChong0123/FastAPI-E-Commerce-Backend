# core/exception_handler.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from exceptions.auth_exceptions import AuthProviderMismatchError, EmailAlreadyExistsError, InvalidCredentialsError, InvalidFacebookTokenError, InvalidGoogleTokenError, InvalidTokenError, RefreshTokenError, TokenExpiredError, UserNotFoundError
from exceptions.cart_exceptions import CartItemNotFoundError, CartNotFoundError
from exceptions.product_exceptions import EbayAuthError, ExternalAPIError, ProductNotFoundError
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
from exceptions.wishlist_exceptions import WishlistNotFoundError

async def email_exists_handler(request: Request, exc: EmailAlreadyExistsError):
    """Handle the EmailAlreadyExistsError by returning a JSON response with a 409 status code."""
    return JSONResponse(
        status_code=409,
        content={"detail": "Email already registered"}
    )
    
async def invalid_credentials_handler(request: Request, exc: InvalidCredentialsError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid email or password"}
    )
    
async def token_expired_handler(request: Request, exc: TokenExpiredError):
        return JSONResponse(
            status_code=401,
            content={"detail": "Token expired"}
        )

async def invalid_token_handler(request: Request, exc: InvalidTokenError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid token"}
    )
    
async def invalid_google_token_handler(request: Request, exc: InvalidGoogleTokenError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid Google token"}
    )
    
async def provider_mismatch_handler(request: Request, exc: AuthProviderMismatchError):
    return JSONResponse(
        status_code=409,
        content={"detail": "Account exists with different login method"}
    )
    
async def fb_token_handler(request: Request, exc: InvalidFacebookTokenError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid Facebook token"}
    )
    
async def external_api_handler(request: Request, exc: ExternalAPIError):
    return JSONResponse(
        status_code=502,
        content={"detail": "Failed to fetch external products"}
    )
    
async def ebay_auth_handler(request: Request, exc: EbayAuthError):
    return JSONResponse(
        status_code=500,
        content={"detail": "eBay authentication failed"}
    )
    
async def product_not_found_handler(request: Request, exc: ProductNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": "Product not found"}
    )
    
async def cart_not_found_handler(request: Request, exc: CartNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": "Cart not found"}
    )
    
async def cart_item_not_found_handler(request: Request, exc: CartItemNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": "Cart item not found"}
    )
    
async def wishlist_not_found_handler(request: Request, exc: WishlistNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": "Wishlist not found"}
    )
    
async def user_not_found_handler(request: Request, exc: UserNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": "User not found"}
    )
    
async def refresh_token_handler(request: Request, exc: RefreshTokenError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid or expired token"}
    )


async def stripe_not_configured_handler(request: Request, exc: StripeNotConfiguredError):
    return JSONResponse(
        status_code=503,
        content={"detail": "Stripe is not configured"},
    )


async def stripe_payment_return_url_not_configured_handler(
    request: Request, exc: StripePaymentReturnUrlNotConfiguredError
):
    return JSONResponse(
        status_code=503,
        content={"detail": "Stripe payment return URL is not configured"},
    )


async def payment_intent_creation_handler(
    request: Request, exc: PaymentIntentCreationError
):
    return JSONResponse(
        status_code=502,
        content={"detail": "Unable to create Stripe payment"},
    )


async def setup_intent_creation_handler(
    request: Request, exc: SetupIntentCreationError
):
    return JSONResponse(
        status_code=502,
        content={"detail": "Unable to create Stripe setup intent"},
    )


async def customer_ownership_handler(request: Request, exc: CustomerOwnershipError):
    return JSONResponse(
        status_code=403,
        content={"detail": "Customer does not belong to user"},
    )


async def stripe_customer_not_configured_handler(
    request: Request, exc: StripeCustomerNotConfiguredError
):
    return JSONResponse(
        status_code=400,
        content={"detail": "Stripe customer is not configured"},
    )


async def payment_method_invalid_handler(
    request: Request, exc: PaymentMethodInvalidError
):
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid payment method"},
    )


async def payment_method_ownership_handler(
    request: Request, exc: PaymentMethodOwnershipError
):
    return JSONResponse(
        status_code=403,
        content={"detail": "Payment method does not belong to user"},
    )


async def setup_intent_not_found_handler(
    request: Request, exc: SetupIntentNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={"detail": "Stripe setup intent not found"},
    )


async def payment_method_retrieval_handler(
    request: Request, exc: PaymentMethodRetrievalError
):
    return JSONResponse(
        status_code=502,
        content={"detail": "Unable to retrieve Stripe payment method"},
    )


async def payment_methods_retrieval_handler(
    request: Request, exc: PaymentMethodsRetrievalError
):
    return JSONResponse(
        status_code=502,
        content={"detail": "Unable to retrieve Stripe payment methods"},
    )
    
    
    
def register_exceptions(app: FastAPI):
    """Register all custom exception handlers with the FastAPI app."""
    app.add_exception_handler(EmailAlreadyExistsError, email_exists_handler)
    app.add_exception_handler(InvalidCredentialsError, invalid_credentials_handler)
    app.add_exception_handler(TokenExpiredError, token_expired_handler)
    app.add_exception_handler(InvalidTokenError, invalid_token_handler)
    app.add_exception_handler(InvalidGoogleTokenError, invalid_google_token_handler)
    app.add_exception_handler(AuthProviderMismatchError, provider_mismatch_handler)
    app.add_exception_handler(InvalidFacebookTokenError, fb_token_handler)
    app.add_exception_handler(ExternalAPIError, external_api_handler)
    app.add_exception_handler(EbayAuthError, ebay_auth_handler)
    app.add_exception_handler(ProductNotFoundError, product_not_found_handler)
    app.add_exception_handler(CartNotFoundError, cart_not_found_handler)
    app.add_exception_handler(CartItemNotFoundError, cart_item_not_found_handler)
    app.add_exception_handler(WishlistNotFoundError, wishlist_not_found_handler)
    app.add_exception_handler(RefreshTokenError, refresh_token_handler)
    app.add_exception_handler(UserNotFoundError, user_not_found_handler)
    app.add_exception_handler(StripeNotConfiguredError, stripe_not_configured_handler)
    app.add_exception_handler(
        StripePaymentReturnUrlNotConfiguredError,
        stripe_payment_return_url_not_configured_handler,
    )
    app.add_exception_handler(PaymentIntentCreationError, payment_intent_creation_handler)
    app.add_exception_handler(SetupIntentCreationError, setup_intent_creation_handler)
    app.add_exception_handler(CustomerOwnershipError, customer_ownership_handler)
    app.add_exception_handler(
        StripeCustomerNotConfiguredError, stripe_customer_not_configured_handler
    )
    app.add_exception_handler(PaymentMethodInvalidError, payment_method_invalid_handler)
    app.add_exception_handler(
        PaymentMethodOwnershipError, payment_method_ownership_handler
    )
    app.add_exception_handler(SetupIntentNotFoundError, setup_intent_not_found_handler)
    app.add_exception_handler(PaymentMethodRetrievalError, payment_method_retrieval_handler)
    app.add_exception_handler(PaymentMethodsRetrievalError, payment_methods_retrieval_handler)