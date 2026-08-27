"""Append-only double-entry ledger (in-memory for the demo).

Every money movement writes two entries: a debit and a credit.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class LedgerEntry:
    payment_id: str
    account: str          # e.g. "merchant_receivable", "fees", "customer_refund"
    debit_cents: int = 0
    credit_cents: int = 0
    memo: str = ""
    at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class Ledger:
    def __init__(self) -> None:
        self.entries: list[LedgerEntry] = []

    def record(self, *entries: LedgerEntry) -> None:
        debits = sum(e.debit_cents for e in entries)
        credits = sum(e.credit_cents for e in entries)
        if debits != credits:
            raise ValueError(f"unbalanced ledger write: {debits} != {credits}")
        self.entries.extend(entries)

    def balance(self, account: str) -> int:
        return sum(
            e.credit_cents - e.debit_cents
            for e in self.entries
            if e.account == account
        )
