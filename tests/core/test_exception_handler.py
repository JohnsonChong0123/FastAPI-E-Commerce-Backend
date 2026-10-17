# tests/core/test_exception_handler.py
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from core.exception_handler import register_exceptions
from exceptions.auth_exceptions import (
    AuthProviderMismatchError,
    EmailAlreadyExistsError, 
    InvalidCredentialsError,
    InvalidGoogleTokenError,
    RefreshTokenError, 
    TokenExpiredError,
    InvalidTokenError,
    InvalidFacebookTokenError,
    UserNotFoundError
)
from exceptions.cart_exceptions import CartItemNotFoundError, CartNotFoundError
from exceptions.product_exceptions import EbayAuthError, ExternalAPIError, ProductNotFoundError
from exceptions.payment_exceptions import (
    CustomerOwnershipError,
    PaymentIntentCreationError,
    PaymentMethodRetrievalError,
    PaymentMethodsRetrievalError,
    SetupIntentCreationError,
    SetupIntentNotFoundError,
    StripeNotConfiguredError,
)
from exceptions.wishlist_exceptions import WishlistNotFoundError

@pytest.fixture
def mock_app():
    """Create a mock FastAPI app with registered exception handlers for testing."""
    app = FastAPI()
    register_exceptions(app)
    return app

@pytest.mark.parametrize("exception_class, expected_status, expected_detail", [
    (EmailAlreadyExistsError, 409, "Email already registered"),
    (InvalidCredentialsError, 401, "Invalid email or password"),
    (TokenExpiredError, 401, "Token expired"),
    (InvalidTokenError, 401, "Invalid token"),
    (InvalidGoogleTokenError, 401, "Invalid Google token"),
    (AuthProviderMismatchError, 409, "Account exists with different login method"),
    (InvalidFacebookTokenError, 401, "Invalid Facebook token"),
    (ExternalAPIError, 502, "Failed to fetch external products"),
    (EbayAuthError, 500, "eBay authentication failed"),
    (ProductNotFoundError, 404, "Product not found"),
    (CartNotFoundError, 404, "Cart not found"),
    (CartItemNotFoundError, 404, "Cart item not found"),
    (WishlistNotFoundError, 404, "Wishlist not found"),
    (UserNotFoundError, 404, "User not found"),
    (RefreshTokenError, 401, "Invalid or expired token"),
    (StripeNotConfiguredError, 503, "Stripe is not configured"),
    (PaymentIntentCreationError, 502, "Unable to create Stripe payment"),
    (SetupIntentCreationError, 502, "Unable to create Stripe setup intent"),
    (CustomerOwnershipError, 403, "Customer does not belong to user"),
    (SetupIntentNotFoundError, 404, "Stripe setup intent not found"),
    (PaymentMethodRetrievalError, 502, "Unable to retrieve Stripe payment method"),
    (PaymentMethodsRetrievalError, 502, "Unable to retrieve Stripe payment methods"),
    
])
def test_exception_handlers_format(mock_app, exception_class, expected_status, expected_detail):
    @mock_app.get("/trigger-error")
    def trigger():
        raise exception_class()

    client = TestClient(mock_app)
    response = client.get("/trigger-error")
    
    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}