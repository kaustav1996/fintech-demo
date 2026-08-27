import pytest

from payments.errors import (
    GatewayDeclinedError,
    InvalidStateError,
    RefundExceedsBalanceError,
)
from payments.models import PaymentMethod, PaymentStatus
from payments.service import PaymentService


@pytest.fixture
def svc():
    return PaymentService()


def _captured(svc, amount=10_000, method=PaymentMethod.CARD):
    p = svc.create_payment(amount, "USD", method, "cus_42", "order #1001")
    svc.authorize(p.id)
    svc.capture(p.id)
    return p


def test_full_lifecycle(svc):
    p = _captured(svc)
    assert p.status is PaymentStatus.CAPTURED
    assert p.fee_cents == 320
    assert svc.ledger.balance("merchant_receivable") == 9_680


def test_cannot_capture_before_authorize(svc):
    p = svc.create_payment(5_000, "USD", PaymentMethod.CARD, "cus_1")
    with pytest.raises(InvalidStateError):
        svc.capture(p.id)


def test_gateway_decline(svc):
    p = svc.create_payment(1_013, "USD", PaymentMethod.CARD, "cus_9")
    with pytest.raises(GatewayDeclinedError):
        svc.authorize(p.id)


def test_partial_refund(svc):
    p = _captured(svc)
    r = svc.refund(p.id, 2_500, reason="customer request")
    assert p.status is PaymentStatus.PARTIALLY_REFUNDED
    assert r.fee_refund_cents == 72  # 290 * 2500 // 10000
    assert p.total_refunded_cents == 2_500


def test_refund_rejects_nonpositive(svc):
    p = _captured(svc)
    with pytest.raises(ValueError):
        svc.refund(p.id, 0)


def test_ledger_stays_balanced(svc):
    p = _captured(svc)
    svc.refund(p.id, 1_000)
    debits = sum(e.debit_cents for e in svc.ledger.entries)
    credits = sum(e.credit_cents for e in svc.ledger.entries)
    assert debits == credits


# -- INC-4471 regressions --------------------------------------------------
# refund() capped the refundable balance at payment.net_cents, which
# subtracts the processing fee. Full refunds failed by exactly the fee.


def test_full_refund_succeeds(svc):
    p = _captured(svc, amount=129_900)
    assert p.fee_cents == 3_797  # the gap reported in INC-4471

    r = svc.refund(p.id, 129_900, reason="cancel subscription")

    assert r.amount_cents == 129_900
    assert p.status is PaymentStatus.REFUNDED
    assert p.total_refunded_cents == 129_900


def test_refund_in_two_parts_covers_full_amount(svc):
    p = _captured(svc, amount=129_900)

    svc.refund(p.id, 100_000, reason="part 1")
    assert p.status is PaymentStatus.PARTIALLY_REFUNDED

    svc.refund(p.id, 29_900, reason="part 2")

    assert p.status is PaymentStatus.REFUNDED
    assert p.total_refunded_cents == 129_900


def test_refund_still_rejects_overrefund(svc):
    """The balance check must still bite -- just at the right threshold."""
    p = _captured(svc, amount=129_900)
    svc.refund(p.id, 100_000)
    # 29_900 is owed; 29_901 is one cent too many
    with pytest.raises(RefundExceedsBalanceError):
        svc.refund(p.id, 29_901)


def test_full_refund_leaves_ledger_balanced(svc):
    p = _captured(svc, amount=129_900)
    svc.refund(p.id, 129_900)

    entries = svc.ledger.entries
    assert sum(e.debit_cents for e in entries) == sum(e.credit_cents for e in entries)
    # Customer got the whole capture back. The merchant is left 30c short --
    # the non-refundable fixed fee component, which the platform retains.
    assert svc.ledger.balance("customer_refund") == 129_900
    assert svc.ledger.balance("merchant_receivable") == -30
    assert svc.ledger.balance("fees") == 30
