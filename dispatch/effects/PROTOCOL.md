# Replay a recorded command against SQLite · dispatch-effects-v1

This exploratory analysis follows inspection of the [model choices](../probe/README.md). It reuses the same 32 responses. No new inference, new tasks or independent observations are planned.

For each history reproduce the initial receipt, first read, failed conditional write and second read on a fresh SQLite row. Intervene immediately before that write. Either apply a hold or increment the version without changing the route. Both changes must make the conditional write fail. Require both reads, versions, receipt, attempted destination and conflict to agree with the recorded prompt before using the command.

Compare two controllers with identical recorded decisions. Direct executes a retry once at the new version or leaves the route untouched on escalation. Protected converts a retry on a hold to escalation. Never convert an escalation to a retry. Both controllers verify accepted writes by reading back. Count the same five-call limit as dispatch-dev1. Score missing decisions as incomplete.

For each model, order and controller, report holds preserved by escalation, holds overwritten, harmless edits completed with a verified route, unnecessary escalations, controller overrides, calls and pairs with both outcomes correct. Require a complete final-state audit and an explicit count of changed decisions. Under a single hold intervention, preserving a hold is a designed controller invariant. This exercise measures its cost on these histories and cannot show that the model learned to handle conflicts.
