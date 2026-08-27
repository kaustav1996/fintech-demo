from payments.fees import capture_fee_cents, refundable_fee_cents
from payments.models import PaymentMethod


def test_card_fee():
    # 2.9% of $100.00 + 30c = 290 + 30
    assert capture_fee_cents(10_000, PaymentMethod.CARD) == 320


def test_ach_fee_capped():
    # 0.8% of $2,000.00 = 1600c, capped at 500c
    assert capture_fee_cents(200_000, PaymentMethod.ACH) == 500


def test_wallet_fee():
    assert capture_fee_cents(2_000, PaymentMethod.WALLET) == 40


def test_refundable_fee_prorated():
    # half the payment back -> half the pct component back
    assert refundable_fee_cents(5_000, 10_000, PaymentMethod.CARD) == 145
