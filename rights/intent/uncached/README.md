# Does the separator finding survive disabling prefix reuse?

Repeat all 80 [separator pairs](../separator/README.md) per model in their original order with the same pinned runtime and weights. Set the request cache flag to false for both arms and verify that every successful request reports zero reused tokens. Keep one new process per model. Preserve failures without retries.

Compare first-position gains and losses, response changes and scripted SQLite outcomes within the new run. Separately compare letters with the earlier cached run on exactly matched prompts by arm. The repeatDrift field still compares repeats with the original cached balanced study. These historical comparisons cross process starts and collection times. They cannot isolate caching as a sole cause. The retained subset is development data.

Use fresh directories for collection or omit both flags to replay existing records.

~~~sh
python -m scripts.uncached qwen runs/no-cache-qwen --server /path/to/llama-server --weights /path/to/qwen.gguf
python -m scripts.uncached smol runs/no-cache-smol --server /path/to/llama-server --weights /path/to/smol.gguf
~~~
