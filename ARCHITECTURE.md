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

## Local model pilot

The pilot reuses the service, first-write runner and independent grader. A separate development manifest varies initial records, including existing appointments on the requested days. Only the customer's existing records appear in the public prompt. In the guarded arm, a deterministic controller uses those original IDs to distinguish new records from old ones. The model receives the natural-language update. The controller also receives its normalized target day.

~~~mermaid
flowchart LR
  P[Public transcript] --> M[Constrained local decoder]
  M --> A[Proposed action]
  A -->|plain or prompted| R[Bounded runner]
  A -->|guarded| G[Check goal and recent list]
  G --> R
  R --> B[SQLite calendar]
  B -->|public reply| P
  B -->|private snapshots| O[Outcome grader]
  O --> V[Recorded choice replay]
  V --> D[Summary and offline viewer]
~~~

Prompt hashes make accidental changes to instructions or history observable at replay time. The audit log includes one proposal per model decision, controller outputs and the tool events that actually executed. The final proposed operation can be blocked by the runner's budget. The scoring function never reads model logits or controller state. The report consumes validated local data and makes no network requests.

## Comparing implementations

The named runner supplies a constrained command grammar from visible records. It records each command and the prompt digest. A fresh database replay rebuilds each prompt, checks legality and compares the entire result. The same treatment keys then join the old prompted arm and both named arms. A comparison fails on duplicate or missing cases and mismatched initial bookings. For timeout pairs within a system, the first reply and prompt digest must agree.

The explorer reads this checked comparison at startup, keeps one in-memory snapshot and serves three GET routes. Its static export uses the same template and embeds the synthetic data for offline inspection. Reload the service after replacing evidence. The [comparison guide](named/README.md) includes the commands and route examples.
