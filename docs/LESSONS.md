# Lessons from the Phase 3 subagent trial (2026-12-23)

Data: `benchmark/results/phase3-trial/`. Three tickets, one run each, model `claude-sonnet-5-6`.

## Result
All three tickets passed hidden and visible tests in one Developer -> Tester -> Reviewer round.

## What this does not show
- **The retry loop never ran.** No Tester failure from agent code and no Reviewer change request, so
  retries, the 3-round limit and escalation are untested.
- **The Reviewer's value is unmeasured.** It approved all three at 5/5. We do not know what it would
  catch in bad code.
- **Ask and refuse are untested** (TODO-019 and TODO-020 were not in the trial).
- **Nothing about local models.** Phase 4 defaults to Ollama with the small Llama 3.2 models on an
  8 GB machine. These results say nothing about how those will do.

## What worked
- The Manager found the cause of the reopen bug (TODO-011) from a vague user report.
- Managers named traps before any code was written: LIKE wildcards and ungrouped `OR` (TODO-007).
- Scope discipline: agents on TODO-001 and TODO-007 saw the reopen bug and left it alone.
- Developers said plainly that they had run nothing.
- The first Tester reported that its command had not run instead of guessing a result.

## Where they got stuck (all harness problems, not reasoning problems)
| Problem | Effect | Fix |
|---|---|---|
| Guard blocked `SubagentHandback` | Agents worked, but no reply reached the main session | Allowed that one tool |
| `$CLAUDE_PROJECT_DIR` unset in the agent's shell | Sandbox command not found | Project-relative path in `tester.md` (not yet re-run with the fixed file) |

The live test before the trial caught the first. Unit tests had passed because they only covered
tools we had thought of. Reading the guard also showed two holes, fixed before any agent ran:
writes into `.git/` (a hook would have run on the host at commit time) and running a copy of the
sandbox script.

## Design changes for Phase 4
1. **The Tester should be code.** Run the checks directly and decide pass/fail from the exit code.
   Call a model only to summarize failures. In the trial, a model did nothing but relay a pass.
2. **Separate "the harness failed" from "the code failed".** The first Tester had to label a
   missing command as a `pytest` failure because the reply format had no other choice. That must
   escalate to the human, not go to the Developer.
3. **Give out-of-scope findings somewhere to go.** Several agents reported the reopen bug. Add an
   `out_of_scope` list to the replies and show it in the approval summary.
4. **Validate every reply** against a schema and handle bad JSON; small local models will produce it.
5. **The orchestrator passes data itself** (files and structured fields), with no retyping.

## Prompt changes to start Phase 4 with
- Manager: separate "acceptance criteria from the ticket" from "extra choices I am proposing". The
  trial plans added requirements (non-ASCII case folding, rejecting `null` priority). Both were
  defensible, but the reader could not tell them apart from the ticket. Also drop `uv run ...`
  commands from criteria, since the Developer cannot run anything.
- Reviewer: always receive the full plan and the diff. Ask it to name one case the tests do not
  cover, so an approval carries some information.
- Developer: the current prompt worked here; keep it until a run shows otherwise.
- Tester (summarizer): add an `infrastructure_error` outcome.

## A gap the trial found in the benchmark
The TODO-007 reference used `icontains`, which on SQLite ignores case only for ASCII: searching
`éclair` did not find `ÉCLAIR`. The agents' solution did, and no hidden test checked it. With the
owner's approval (2026-12-23) the reference was fixed and a hidden test added. The trial's solution
was re-graded against the new tests and still passes (`regrade-TODO-007.txt`).
