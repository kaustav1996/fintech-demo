"""Exception hierarchy for FinPay Core."""


class PaymentError(Exception):
    """Base class for all payment errors."""


class PaymentNotFoundError(PaymentError):
    pass


class InvalidStateError(PaymentError):
    """Operation not allowed in the payment's current status."""


class RefundExceedsBalanceError(PaymentError):
    """Requested refund is larger than the refundable balance."""

    def __init__(self, payment_id: str, requested_cents: int, available_cents: int):
        self.payment_id = payment_id
        self.requested_cents = requested_cents
        self.available_cents = available_cents
        super().__init__(
            f"refund of {requested_cents}c exceeds refundable balance "
            f"of {available_cents}c on {payment_id}"
        )


class GatewayDeclinedError(PaymentError):
    pass
