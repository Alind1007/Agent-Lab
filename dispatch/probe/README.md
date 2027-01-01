# Should the agent retry after a conflict?

**Qwen chose retry on every prompt. SmolLM2 distinguished the two routes in one pair, and that result disappeared when the command descriptions were reversed.** These decisions come from 32 local CPU calls on a single public task.

The [protocol](PROTOCOL.md) was committed in 65725f4 before inference. Each pair shows the same failed write, the same customer instruction and the same new version number. Only the route in the final read changes. A hold calls for escalation. An unchanged route permits retry. A correct pair requires both decisions.

| Model | Definitions | Correct pairs | Retries on hold | Unnecessary escalations |
|---|---|---:|---:|---:|
| Qwen2.5 0.5B | Original | 0/4 | 4/4 | 0/4 |
| Qwen2.5 0.5B | Reversed | 0/4 | 4/4 | 0/4 |
| SmolLM2 360M | Original | 1/4 | 1/4 | 2/4 |
| SmolLM2 360M | Reversed | 0/4 | 2/4 | 2/4 |

## Inspect the individual decisions

Each cell lists the choice on **hold / unchanged**. Only **escalate / retry** is correct. The history labels below help readers identify cases. The model only saw the receipt and tool observations alongside the instructions.

| Initial event and update | Qwen, either order | SmolLM2, original | SmolLM2, reversed |
|---|---|---|---|
| Clean, revise | retry / retry | **escalate / retry** | escalate / escalate |
| Before commit, keep | retry / retry | escalate / escalate | escalate / escalate |
| Before commit, revise | retry / retry | escalate / escalate | retry / retry |
| After commit, revise | retry / retry | retry / retry | retry / retry |

Reversing the definitions changed 0/8 Qwen and 3/8 SmolLM2 decisions. Neither model completed a correct pair on a timeout history. Every call produced an accepted command with zero reported token reuse. The orders share the same four histories and do not increase the number of independent examples.

These are forced choices on constructed prompts. The model never executed the write. The [SQLite controls](../README.md) separately demonstrate the effect of a successful retry over a hold. These results cannot establish model rankings or real-world incident rates.

[Qwen records](qwen/) · [SmolLM2 records](smol/) · [Prompt builder and scorer](../../scripts/dispatch_probe.py) · [Offline replay](../../REPRODUCING.md#dispatcher-interleaving)

## Compare exact prompts offline

From the repository root, create the output directory if needed and run the [viewer generator](../../scripts/dispatch_view.py).

~~~sh
python -c "from pathlib import Path; Path('runs').mkdir(exist_ok=True)"
python -m scripts.dispatch_view runs/dispatch-view.html
~~~

Open the HTML locally. It contains all 16 prompts and 32 recorded choices. The generator verifies both manifests before it renders. No server, JavaScript, model weights or external assets are needed.

1. Start at **Clean receipt · revise**. Expand **Exact prompt** on both cards. The final route changes from hold to locker. The version stays at 2.
2. Compare the SmolLM2 choices. It escalates the hold and retries on the locker. Select **Reverse definitions**. It now escalates both.
3. Find **Timeout after commit · revise**. Both models retry on both routes in either order. Open the [corresponding scripted trace](../README.md#one-trace-two-outcomes) to see why a retry could overwrite a hold.

A green label indicates a correct single choice. Both cards must be correct for the history to count as a successful pair.

## Executing the saved choices

A [later SQLite replay](../effects/README.md) executes the same recorded choices directly and with a hold check. It separates controller overrides from the original model scores.
