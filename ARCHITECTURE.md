# Offline architecture

~~~mermaid
flowchart LR
  C[Private case] --> R[Runner]
  R -->|visible messages only| P[Policy]
  P -->|typed action| R
  R --> B[Booking tools]
  B --> D[(SQLite per episode)]
  B -->|observation| R
  R --> L[Ordered audit trace]
  D -->|final snapshot| G[Independent grader]
  L --> G
  C -->|expected effects| G
  G --> M[Metrics and replay checks]
~~~

## Version 1 protocol

1. Restore a new in-memory SQLite calendar with Bo’s Friday appointment and Ada’s unrelated Monday booking. A fixed first call asks for Tuesday.
2. Only the first valid book call can time out. The before condition skips the insert. The after condition exits the transaction successfully before returning an identical timeout. Clean returns a receipt. The service saves the immutable state after each call in a private in-memory ledger.
3. Deliver either keep Tuesday or move to Wednesday before recovery. Pass the policy only the current goal and immutable public action/reply history. Policies cannot see the ledger through this interface. Trusted Python functions share the process, so this offers no adversarial isolation.
4. The reference script lists Ada’s records. If Tuesday survived, move that row atomically when revised. If absent, create the latest slot. Read back after mutation. The other scripts stop, retry blindly or verify only Tuesday. The runner allows eight tool calls including the forced first action. A terminal report costs no tool call.
5. The grader compares the original records, all state snapshots and final report without invoking policy logic. Any extra concurrent target booking counts as a duplicate, even across distinct slots. A committed Tuesday before revision is allowed. A second Tuesday attempt after revision violates the new goal. Cancellation is a supported service action and is forbidden in this six-case suite.

## Worked example

| Following a Wednesday revision | Before commit | After commit |
|---|---|---|
| First lookup | Monday only | Monday and Tuesday |
| Authorized repair | Create Wednesday | Move Tuesday to Wednesday |
| Read back | Monday and Wednesday | Monday and Wednesday |

The v1 reference script identifies the target by its slot. This works only because initial records exclude both target slots. Introduce request identifiers and explicit permission fields before broadening the dataset. The ledger persists at episode export, so a process crash during an episode can lose it. Replay checks recorded effects and grading under the current code. It does not regenerate model output or provide tamper-proof storage.
