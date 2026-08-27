---
description: Reset this demo repo to its pristine pre-demo baseline
allowed-tools: Bash(git status:*), Bash(git reset:*), Bash(git clean:*), Bash(git stash:*), Bash(git log:*), Bash(git branch:*), Bash(git tag:*), Bash(rm -rf .pytest_cache payments/__pycache__ tests/__pycache__), Bash(rtk proxy python -m pytest*), Bash(grep:*)
---

Reset the FinPay demo repo to the `demo-baseline` tag so the interview
demo can be run from scratch.

The baseline state is: the INC-4471 bug is PRESENT in
`payments/service.py` (`available_cents = payment.net_cents`), and the
suite is 10 passing tests. Act 1 of `docs/DEMO-RUNBOOK.md` regenerates
the fix and 4 regression tests; this command throws that work away.

Do this:

1. Show what will be discarded:
   `git status --short`
   `git log --oneline demo-baseline..HEAD`

2. Preserve anything that would otherwise be lost. These are two
   different cases — check BOTH:

   a. **Uncommitted changes** (`git status --short` non-empty):
      `git stash push -u -m "pre-reset $(date +%Y%m%d-%H%M%S)"`

   b. **Commits ahead of the tag** (`git log demo-baseline..HEAD`
      non-empty): a stash does NOT cover these — with a clean tree it
      is a no-op, and `reset --hard` would leave them reflog-only.
      Give them a permanent ref instead:
      `git branch "demo-run-$(date +%Y%m%d-%H%M%S)" HEAD`

   Skip whichever case does not apply. If both are empty, skip step 2
   entirely.

3. Reset to the baseline:
   `git reset --hard demo-baseline`
   `git clean -fd`

4. Clear Python caches so the demo starts cold. Do this with explicit
   removals, NOT `git clean -fdX`:
   `rm -rf .pytest_cache payments/__pycache__ tests/__pycache__`

   Paths are listed explicitly rather than using
   `find . -name __pycache__ -exec ...`: rtk intercepts `find` and
   rejects `-exec`/compound predicates, so the find form fails here.
   If a new package dir is added to the repo, add its `__pycache__`
   to this line.

   Why not `-X`: it deletes every git-ignored file, which includes
   `.claude/settings.local.json` (your local permission grants).
   That file is gitignored specifically so plain `git clean -fd`
   skips it — `-X` would defeat that and delete it unrecoverably.

5. Verify the baseline is correct — BOTH must hold, report if not:
   - `rtk proxy python -m pytest -q` → exactly **10 passed**
     (use `rtk proxy`; plain pytest is mangled by rtk's output filter
     and misreports "No tests collected")
   - `grep -n "available_cents = " payments/service.py` → must show
     `payment.net_cents` (the bug), NOT `amount_cents - total_refunded_cents`

6. Confirm `.claude/settings.local.json` still exists if it did before
   the reset. If it vanished, say so plainly — it is not recoverable.

7. Report in two lines: tests passing, bug present, ready to demo.
   Name any stash or `demo-run-*` branch you created.

Do not commit anything. Do not push. Do not touch
`docs/DEMO-RUNBOOK.md`.

Note: `demo-run-*` branches accumulate across demos. Prune old ones
manually with `git branch -D <name>` when they are no longer wanted.
