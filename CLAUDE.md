# Project conventions for Claude Code

- All monetary amounts are integer **minor units (cents)** — never floats.
- The ledger must stay balanced: every `ledger.record()` call's debits
  must equal its credits.
- Any bug fix must ship with a regression test in `tests/`.
- Run `python -m pytest -q` before declaring work complete.
- Follow existing code style: dataclasses, type hints, no new deps.
