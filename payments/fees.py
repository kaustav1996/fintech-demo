"""Processing-fee schedule.

Card:   2.9% + 30c
ACH:    0.8%, capped at 500c
Wallet: 1.5% + 10c

Fees are computed on the gross amount at capture time. On refunds,
the proportional share of the *percentage* component is returned to
the merchant; fixed components are not refundable (matches gateway
behaviour).
"""
from __future__ import annotations

from .models import PaymentMethod

_PERCENT_BPS = {
    PaymentMethod.CARD: 290,
    PaymentMethod.ACH: 80,
    PaymentMethod.WALLET: 150,
}
_FIXED_CENTS = {
    PaymentMethod.CARD: 30,
    PaymentMethod.ACH: 0,
    PaymentMethod.WALLET: 10,
}
_ACH_CAP_CENTS = 500


def capture_fee_cents(amount_cents: int, method: PaymentMethod) -> int:
    pct = amount_cents * _PERCENT_BPS[method] // 10_000
    fee = pct + _FIXED_CENTS[method]
    if method is PaymentMethod.ACH:
        fee = min(fee, _ACH_CAP_CENTS)
    return fee


def refundable_fee_cents(
    refund_amount_cents: int, original_amount_cents: int, method: PaymentMethod
) -> int:
    """Percentage component of the fee, prorated to the refund amount."""
    if original_amount_cents == 0:
        return 0
    pct_component = original_amount_cents * _PERCENT_BPS[method] // 10_000
    return pct_component * refund_amount_cents // original_amount_cents
