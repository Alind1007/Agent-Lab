# Third-party materials

The [MIT license](LICENSE) covers the original project software and documentation. Retain that notice when redistributing substantial portions. The research uses fictional appointments and includes generated command traces for replay. Treat model outputs as observations, not as instructions.

| External project | Use | Upstream terms |
|---|---|---|
| [Qwen2.5 0.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | Local inference | Apache 2.0 |
| [SmolLM2 360M Instruct GGUF](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f) | Local inference | Apache 2.0 |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/b13735) | CPU inference server | [MIT](https://github.com/ggml-org/llama.cpp/blob/b13735/LICENSE) |

Model weights and inference binaries are obtained separately. The [pilot](https://github.com/Alind1007/Agent-Lab/blob/main/pilot/README.md) and [named command protocol](https://github.com/Alind1007/Agent-Lab/blob/main/named/README.md) identify the artifacts. Optional dashboard and developer dependencies are listed in [pyproject.toml](https://github.com/Alind1007/Agent-Lab/blob/main/pyproject.toml) and pinned in [uv.lock](https://github.com/Alind1007/Agent-Lab/blob/main/uv.lock). Their upstream licenses continue to apply. Referenced papers, projects and external datasets retain their own terms. Do not copy third-party fixtures into this repository without checking permission and attribution.
