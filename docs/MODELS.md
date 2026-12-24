# Models

Rule (B2 Legal 3): every model we use is listed here with its license and a link. No weights are committed; users download models through Ollama. Licenses checked on the official Ollama pages on **2026-12-22**.

## Candidates for this machine (Apple M2, 8 GB RAM) - none selected yet

| Model | Download size | License | Permissive? | Source |
|---|---|---|---|---|
| `qwen2.5-coder:1.5b` | ~1 GB (size not re-checked) | Apache 2.0 | Yes | https://ollama.com/library/qwen2.5-coder:1.5b |
| `qwen2.5-coder:3b` | 1.9 GB | **Qwen Research License** | **No: do not use without owner approval** | https://ollama.com/library/qwen2.5-coder:3b |
| `qwen2.5-coder:7b` | 4.7 GB | Apache 2.0 | Yes, but very tight on 8 GB RAM (untested) | https://ollama.com/library/qwen2.5-coder:7b |

## Already installed on this machine

| Model | Size | License | Permissive? |
|---|---|---|---|
| `llama3.2:3b` | 2.0 GB | Llama 3.2 Community License (custom) | Approved by owner 2026-12-23 (custom license; terms still to be read and linked before release) |
| `llama3.2:1b` | 1.3 GB | Llama 3.2 Community License (custom) | Approved by owner 2026-12-23 |

`qwen2.5-coder:7b` (4.7 GB, Apache 2.0, checked with `ollama show --license` on 2026-12-23) was
also downloaded, with the owner's approval. It is too heavy for this 8 GB machine: do not run it
here.

Not yet verified: whether any model is fast and accurate enough to complete tickets on 8 GB. That will be measured in Phase 4, not assumed.
