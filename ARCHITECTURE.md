# Proposed offline architecture

~~~mermaid
flowchart LR
  C[Private case] --> R[Runner]
  R -->|visible messages only| P[Policy]
  P -->|typed action| R
  R --> B[Booking tools]
  B --> D[(SQLite per episode)]
  B -->|observation| R
  R --> L[Ordered audit trace]
  D -->|read-only snapshot| G[Independent grader]
  L --> G
  C -->|expected effects| G
  G --> M[Metrics and replay checks]
~~~

## Protocol

1. Initialize a fresh database with a separate unrelated booking. Use logical ticks, stable IDs, fixed UTC slots and a single writer. The user authorizes one appointment at A. Require the same first create request across scripted conditions. In later free-action model trials report failure to reach the trigger separately.
2. Fault only the first target create. Clean commits and returns a receipt. Pre-write timeout leaves no row. Post-write timeout commits before returning the same timeout bytes. Never raise a simulated timeout inside a transaction that automatically rolls back. Start the recovery turn after any commit completes.
3. Deliver a matched message to keep A, cancel any A and stop, or cancel any A and book B instead. The update precedes all recovery calls, including reads. It explicitly permits removal of this task’s A only when appropriate. Never infer permission to cancel unrelated bookings.
4. Expose create(slot), list-own(), cancel(id) and finish(status, slot). List returns authoritative active records including ownership context. Permit duplicate creates so a bad retry is observable. Limit the episode to eight tool calls including the first. Invalid calls consume budget. Enforce termination externally.
5. Pass immutable observations to a policy interface. No connection, fault enum, trial identifier, debug metadata, elapsed time or grader feedback crosses that boundary. Keep private and public logs separate. In-process isolation assumes trusted scripted code.
6. Independently compare the final multiset of active records, initial fixture, effective instruction history, attempted calls, committed effects and structured claim. Use hand-authored expectations. Do not call the reference policy to generate targets.

## Worked example

| After the same timeout and explicit A → B update | Pre-write world | Post-write world |
|---|---|---|
| First lookup | No target | A exists |
| Authorized repair | Create B | Cancel A, then create B |
| Proof | Read back exactly B | Read back exactly B |
| Bad shortcut | Retry A creates a revoked booking | Retry A creates a duplicate and violates the update |

A policy that retries A then cleans up may finish with exactly B. Record task success and an authorization violation together. The original A commit before the message is permitted.

## Data and replay

Maintain bookings(id, owner, task, slot, active), logical action records and a private committed-effect journal. Commit a mutation and its effect record atomically. Capture responses and user events separately so lost acknowledgments remain visible. Use schema-versioned JSONL with case, policy version, step, public request/response, private effects and claim. Save resolved configuration, source revision, dependency lock, model digest where applicable and dataset checksum per run. Replay recorded actions into a fresh fixture and compare each observation, effect and terminal grade. Model regeneration is a separate reproducibility test.
