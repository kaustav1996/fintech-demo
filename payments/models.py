"""Domain models for the FinPay payment platform.

All monetary amounts are stored as integer minor units (cents)
to avoid floating point errors.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class PaymentStatus(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    PARTIALLY_REFUNDED = "partially_refunded"
    REFUNDED = "refunded"
    FAILED = "failed"


class PaymentMethod(str, Enum):
    CARD = "card"
    ACH = "ach"
    WALLET = "wallet"


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Refund:
    payment_id: str
    amount_cents: int
    fee_refund_cents: int
    reason: str
    id: str = field(default_factory=lambda: _new_id("re"))
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class Payment:
    amount_cents: int
    currency: str
    method: PaymentMethod
    customer_id: str
    description: str = ""
    id: str = field(default_factory=lambda: _new_id("pay"))
    status: PaymentStatus = PaymentStatus.PENDING
    fee_cents: int = 0
    refunds: list[Refund] = field(default_factory=list)
    created_at: datetime = field(default_factory=_utcnow)
    captured_at: datetime | None = None

    @property
    def total_refunded_cents(self) -> int:
        return sum(r.amount_cents for r in self.refunds)

    @property
    def net_cents(self) -> int:
        """Amount captured minus fees and refunds."""
        return self.amount_cents - self.fee_cents - self.total_refunded_cents
