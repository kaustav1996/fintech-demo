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
