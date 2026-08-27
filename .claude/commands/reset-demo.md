---
description: Reset this demo repo to its pristine pre-demo baseline
allowed-tools: Bash(git status:*), Bash(git reset:*), Bash(git clean:*), Bash(git stash:*), Bash(git log:*), Bash(git tag:*), Bash(rtk proxy python -m pytest*), Bash(grep:*)
---

Reset the FinPay demo repo to the `demo-baseline` tag so the interview
demo can be run from scratch.

The baseline state is: the INC-4471 bug is PRESENT in
`payments/service.py` (`available_cents = payment.net_cents`), and the
suite is 10 passing tests. Act 1 of `docs/DEMO-RUNBOOK.md` regenerates
the fix and 4 regression tests; this command throws that work away.

Do this:

1. Show what will be discarded:
   `git status --short` and `git log --oneline demo-baseline..HEAD`

2. If there are uncommitted changes or commits ahead of the tag, stash
   them so nothing is lost outright:
   `git stash push -u -m "pre-reset $(date +%Y%m%d-%H%M%S)"`
   (skip if the tree is already clean and at the tag)

3. Reset to the baseline:
   `git reset --hard demo-baseline`
   `git clean -fd`

4. Clear Python caches so the demo starts truly cold:
   `git clean -fdX`

5. Verify the baseline is correct — BOTH must hold, report if not:
   - `rtk proxy python -m pytest -q` → exactly **10 passed**
   - `grep -n "available_cents" payments/service.py` → must show
     `payment.net_cents` (the bug), NOT `amount_cents - total_refunded_cents`

6. Report the result in two lines: tests passing, bug present, ready to
   demo. Mention the stash name if you created one.

Do not commit anything. Do not touch `docs/DEMO-RUNBOOK.md`.
