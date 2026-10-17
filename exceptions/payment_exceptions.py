class StripeNotConfiguredError(Exception):
    pass


class StripePaymentReturnUrlNotConfiguredError(Exception):
    pass


class PaymentIntentCreationError(Exception):
    pass


class SetupIntentCreationError(Exception):
    pass


class CustomerOwnershipError(Exception):
    pass


class StripeCustomerNotConfiguredError(Exception):
    pass


class PaymentMethodInvalidError(Exception):
    pass


class PaymentMethodOwnershipError(Exception):
    pass


class SetupIntentNotFoundError(Exception):
    pass


class PaymentMethodRetrievalError(Exception):
    pass


class PaymentMethodsRetrievalError(Exception):
    pass
