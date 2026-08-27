"""PaymentService — orchestrates the payment lifecycle.

create -> authorize -> capture -> (partial) refund(s)
"""
from __future__ import annotations

from .errors import (
    InvalidStateError,
    PaymentNotFoundError,
    RefundExceedsBalanceError,
)
from .fees import capture_fee_cents, refundable_fee_cents
from .gateway import MockGateway
from .ledger import Ledger, LedgerEntry
from .models import Payment, PaymentMethod, PaymentStatus, Refund


class PaymentService:
    def __init__(self, gateway: MockGateway | None = None, ledger: Ledger | None = None):
        self.gateway = gateway or MockGateway()
        self.ledger = ledger or Ledger()
        self._payments: dict[str, Payment] = {}
        self._auth_refs: dict[str, str] = {}
        self._capture_refs: dict[str, str] = {}

    # -- lifecycle ---------------------------------------------------------

    def create_payment(
        self,
        amount_cents: int,
        currency: str,
        method: PaymentMethod,
        customer_id: str,
        description: str = "",
    ) -> Payment:
        if amount_cents <= 0:
            raise ValueError("amount must be positive")
        payment = Payment(
            amount_cents=amount_cents,
            currency=currency,
            method=method,
            customer_id=customer_id,
            description=description,
        )
        self._payments[payment.id] = payment
        return payment

    def authorize(self, payment_id: str) -> Payment:
        payment = self.get(payment_id)
        if payment.status is not PaymentStatus.PENDING:
            raise InvalidStateError(f"cannot authorize from {payment.status}")
        auth_ref = self.gateway.authorize(
            payment.amount_cents, payment.currency, payment.method.value
        )
        self._auth_refs[payment.id] = auth_ref
        payment.status = PaymentStatus.AUTHORIZED
        return payment

    def capture(self, payment_id: str) -> Payment:
        from datetime import datetime, timezone

        payment = self.get(payment_id)
        if payment.status is not PaymentStatus.AUTHORIZED:
            raise InvalidStateError(f"cannot capture from {payment.status}")
        self._capture_refs[payment.id] = self.gateway.capture(
            self._auth_refs[payment.id]
        )
        payment.fee_cents = capture_fee_cents(payment.amount_cents, payment.method)
        payment.status = PaymentStatus.CAPTURED
        payment.captured_at = datetime.now(timezone.utc)
        self.ledger.record(
            LedgerEntry(
                payment.id,
                "customer_funds",
                debit_cents=payment.amount_cents,
                memo="capture",
            ),
            LedgerEntry(
                payment.id,
                "merchant_receivable",
                credit_cents=payment.amount_cents - payment.fee_cents,
                memo="capture",
            ),
            LedgerEntry(
                payment.id, "fees", credit_cents=payment.fee_cents, memo="capture fee"
            ),
        )
        return payment

    def refund(self, payment_id: str, amount_cents: int, reason: str = "") -> Refund:
        payment = self.get(payment_id)
        if payment.status not in (
            PaymentStatus.CAPTURED,
            PaymentStatus.PARTIALLY_REFUNDED,
        ):
            raise InvalidStateError(f"cannot refund from {payment.status}")
        if amount_cents <= 0:
            raise ValueError("refund amount must be positive")

        # Refundable balance is what the customer is still owed, NOT the
        # merchant's net. The processing fee is a merchant cost and must not
        # reduce what can be returned to the customer (INC-4471).
        available_cents = payment.amount_cents - payment.total_refunded_cents
        if amount_cents > available_cents:
            raise RefundExceedsBalanceError(
                payment.id, amount_cents, available_cents
            )

        fee_refund = refundable_fee_cents(
            amount_cents, payment.amount_cents, payment.method
        )
        self.gateway.refund(self._capture_refs[payment.id], amount_cents)
        refund = Refund(
            payment_id=payment.id,
            amount_cents=amount_cents,
            fee_refund_cents=fee_refund,
            reason=reason,
        )
        payment.refunds.append(refund)
        payment.status = (
            PaymentStatus.REFUNDED
            if payment.total_refunded_cents >= payment.amount_cents
            else PaymentStatus.PARTIALLY_REFUNDED
        )
        self.ledger.record(
            LedgerEntry(
                payment.id,
                "merchant_receivable",
                debit_cents=amount_cents - fee_refund,
                memo=f"refund {refund.id}",
            ),
            LedgerEntry(
                payment.id,
                "fees",
                debit_cents=fee_refund,
                memo=f"fee refund {refund.id}",
            ),
            LedgerEntry(
                payment.id,
                "customer_refund",
                credit_cents=amount_cents,
                memo=f"refund {refund.id}",
            ),
        )
        return refund

    # -- queries -----------------------------------------------------------

    def get(self, payment_id: str) -> Payment:
        try:
            return self._payments[payment_id]
        except KeyError:
            raise PaymentNotFoundError(payment_id) from None
