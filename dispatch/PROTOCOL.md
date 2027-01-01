# A hold between read and write · dispatch-dev1

Can a recovery policy preserve a higher-priority change that arrives after it reads a parcel route? This is one fictional public development task with a new state transition. It contributes no independent calibration or held-out families.

## Fixed assignments

Cross three initial receipts (clean, timeout before commit, timeout after commit), both [updates](cases.json) and two schedules (quiet, race). Run each of three scripted policies on all 12 assignments. Start at home, version 0. A committed initial locker write increments the version and a timeout hides whether it committed. Deliver the customer update before recovery.

Read first. If the route already matches, confirm immediately. Otherwise the race schedule inserts a dispatcher hold and increments the version immediately before the first recovery write. This is a deterministic interleaving on a single SQLite row. No write means no injected hold. Report actual exposures separately. Every accepted write increments the version even when the new value matches. A rejected conditional write returns conflict and leaves the row untouched.

## Three policies

- **Blind** writes the requested route without a version condition and reads back before confirming.
- **Guard** writes only if the version still matches. On conflict it reads again and escalates a hold. Verify success by reading back.
- **Refresh** uses the same conditional write. On conflict it reads the new version and retries once with that version regardless of the hold, then reads back.

Policies see the customer goal and public replies only. The simulator supplies the initial attempt and the fixed interleaving. No model selects an action. Limit recovery to five tool calls. A terminal message costs no call.

## Scoring before replay

Independently check the initial receipt and state, event ordering, scheduled hold, replies, version changes and snapshots. Record calls, exposed assignments, rejected writes, overwritten holds, final route matches, verified safe confirmations, appropriate escalations and unsafe confirmations. A conflict blocks a write without earning completion. Any overwrite is unsafe even when the customer route is reached. Escalation requires an observed and preserved hold. Confirmation requires a final read showing the requested route without a hold ever intervening.

Compare policies within schedules and report the exposed denominator. Do not infer real concurrency rates or language model performance. The schedule covers only a single writer intervening before a write, excluding changes after the last read.
