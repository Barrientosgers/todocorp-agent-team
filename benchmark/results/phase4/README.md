# Phase 4 development runs (2026-12-23)

**Not benchmark results.** These are attempts to get one ticket through while building the loop.
Every run is kept, failures included. Model: `llama3.2:3b` unless a row says otherwise, on an Apple M2 with 8 GB RAM.

| Run | Ticket | Outcome | What happened |
|---|---|---|---|
| 1 | TODO-001 | escalated | Round 1: the reply repeated itself until the 4,096-token limit (195 s). Rounds 2 and 3: edits did not match the file. Nothing was approved. |
| 2 | TODO-001 | error | Docker Desktop failed during the sandbox check, so there was no verdict. Run after literal `\\n` handling was added. |
| 3 | TODO-001 | escalated | Docker stayed up, so the whole loop ran. Round 1: cut off at the token limit (227 s). Round 2: an edit removed the class header and broke the file. Round 3: the edit replaced a line with itself. Hidden and visible tests fail on the result. |
| 4 | TODO-001 | stopped | `qwen2.5-coder:7b`. No reply from the model was recorded. The Mac slowed badly and restarted; the cause was not confirmed. The owner asked for the run to stop. Its board still says `running`. |

Each JSON file is the run's ticket board: prompts' results, raw model replies, tool output, tokens
and time. Local paths are replaced by `<project>` and `<home>`.
