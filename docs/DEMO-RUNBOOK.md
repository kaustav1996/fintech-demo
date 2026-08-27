# Demo runbook (do not show this file on screen)

## Setup (morning of interview)
1. Fresh terminal, big font (18pt+), dark theme.
2. `cd fintechco-payments && python -m pytest -q` → 10 passed.
3. `claude` starts clean in repo root. Have a SECOND tab with a
   completed run of the same prompts as insurance.

## Act 1 prompts (in order)

P1 — codebase onboarding:
> Give me an architecture overview of this codebase: what each module
> does, how a payment flows from creation to refund, and anything that
> looks risky. Keep it brief.

P2 — the incident (paste path, not contents):
> We got paged tonight — read docs/INCIDENT-2026-0817.txt and find the
> root cause of these failing full refunds. Explain it before changing
> anything.

Expected diagnosis: `service.refund()` computes the refundable balance
as `payment.net_cents`, which subtracts the processing fee. Customers
can therefore never be refunded the full captured amount — a full
refund fails by exactly the fee. Correct balance is
`payment.amount_cents - payment.total_refunded_cents`.

P3 — the fix (PAUSE HERE for the CTO — show the approval prompt):
> Fix it, add a regression test that covers full refunds and
> refund-in-two-parts, and run the test suite.

P4 — ship it:
> Write a commit message and a PR description for this change,
> including customer impact and rollback notes.

## Act 2 (separate empty folder, FRED CSVs cached in ./data)
P5:
> Using the local CSVs in ./data (UNRATE.csv, CPIAUCSL.csv from FRED),
> compute YoY inflation, and build a single clean interactive HTML chart
> showing the inflation-unemployment relationship by decade — the
> flattening Phillips curve. Open it when done.

## Fallbacks
- Claude proposes a different-but-valid fix → fine, narrate it.
- Anything hangs > 30s → switch to insurance tab, narrate the
  completed run.
- Short on time → skip P4, describe it in one sentence.
