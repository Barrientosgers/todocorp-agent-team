# Phase 3 learning trial (2026-12-23)

**Not a benchmark result.** One run per ticket, three tickets, and the main session that ran the
agents also wrote the tickets' hidden tests. Do not quote these as benchmark numbers.

- Agents: the four subagents in `.claude/agents/`, run in Claude Code. Model: `claude-sonnet-5-6`.
- Grading: `uv run python -m benchmark.grader workspace <ticket> <path>` (Docker sandbox).

| Ticket | Level | Rounds | Tester | Reviewer | Hidden tests | Visible tests | Tokens* | Agent time* |
|---|---|---|---|---|---|---|---|---|
| TODO-001 | 1 | 1 | pass (46 tests) | approve, 5/5 | pass | pass | 72,334 | 66 s |
| TODO-007 | 2 | 1 | pass (47 tests) | approve, 5/5 | pass | pass | 72,856 | 83 s |
| TODO-011 | 3 | 1 | pass (35 tests) | approve, 5/5 | pass | pass | 66,064 | 41 s |

\* Sum over the ticket's agents of the token count and duration Claude Code reported for each.
We have not checked what that token count includes. TODO-011 includes the Tester run that failed
to start (8,621 tokens, 5 s).

## Files
- `<ticket>/*.jsonl`: per agent, the prompt, tool calls, failed or blocked calls, sandbox output and
  reply, extracted from Claude Code transcripts. Successful file reads and the model's thinking are
  left out. Local paths are replaced by `<project>` and `<home>`.
- `<ticket>/change.diff`: what the Developer changed.
- `guard-test/`: the live test of the file and command guard. It ran in two stages: the first
  attempt showed the guard also blocked the agents' replies.
- `grades.txt`: grader output.
- `regrade-TODO-007.txt`: TODO-007 graded again after a hidden test for accented letters was added
  on 2026-12-23 (after the trial). The agents' code was not changed.

## Where the run differed from the planned protocol
- The Tester definition used `$CLAUDE_PROJECT_DIR`, which was not set in the agent's shell. The
  command failed (TODO-011, `3a`). Later Tester prompts gave the absolute command by hand.
- Reviewers got the Manager's plan **summary** only, not the full plan, and read the diff from a file.
- The three tickets ran in parallel, each in its own workspace.
