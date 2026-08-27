# FinPay Core

Internal payment-processing library powering FinTechCo's digital
payments products.

## Modules
| Module | Purpose |
|---|---|
| `payments/models.py` | Payment / Refund domain models (amounts in integer cents) |
| `payments/service.py` | Lifecycle orchestration: create → authorize → capture → refund |
| `payments/fees.py` | Processing-fee schedule and refund proration |
| `payments/ledger.py` | Append-only double-entry ledger |
| `payments/gateway.py` | Mock acquiring-gateway client |
| `payments/errors.py` | Exception hierarchy |

## Running tests
```bash
pip install -r requirements.txt
python -m pytest
```

## Fee schedule
Card 2.9% + 30c · ACH 0.8% (capped $5) · Wallet 1.5% + 10c.
Fixed fee components are non-refundable; percentage components are
prorated on refunds.
