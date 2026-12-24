# Progress log

## Phase 0: Setup and machine check - APPROVED (2026-12-23)

### Machine report (measured 2026-12-22)
- Apple M2, **8 GB RAM**, 56 GB free disk (460 GB volume, 87% used)
- System Python 3.9.6 (too old); `uv` provides Python 3.12.12, pinned in `.python-version`
- uv 0.13.13, git 2.56.1, gh 2.102.0 (logged in), make 3.81, Node 26.14.0
- Docker Desktop 29.1.3 installed but **daemon not running**; Colima not installed
- Ollama 0.40.22; models present: llama3.2:3b, llama3.2:1b

### Decisions (all reversible, please confirm)
- Package manager: uv (already installed, lockfile `uv.lock`).
- Secret scanner: `detect-secrets` (Apache-2.0, Python, no extra binary) instead of gitleaks. Baseline in `.secrets.baseline`.
- One root `pyproject.toml` for now; `todocorp/pyproject.toml` is deferred to Phase 1 when the app has its own dependencies.
- Pre-commit hooks are "local" hooks that run the uv-pinned tools (no downloaded hook repos).
- LICENSE file **not created yet**: B2 says to ask the owner for the exact name first.
- GitHub Actions pinned to major versions: actions/checkout v7 (latest v7.0.1), astral-sh/setup-uv pinned to exact v10.4.2 (it publishes no floating major tag; first CI run failed on `@v10`), both MIT, checked via the GitHub API on 2026-12-22.

### Open questions / flags
- MPL-2.0 licenses on two transitive dev-only packages (certifi, pathspec): not on the permissive list. Listed as pending exceptions in `scripts/check_licenses.py`.
- `qwen2.5-coder:3b` is under the Qwen Research License (see `docs/MODELS.md`).
- Llama 3.2 models already installed use a custom license.
- 8 GB RAM is tight for 7B models.
- Docker daemon must be started before Phase 4.
- CI has not run yet (nothing pushed).
- GitHub repo created **private**: https://github.com/Barrientosgers/todocorp-agent-team (remote `origin`). Nothing pushed yet. Git commits use the owner's real email as author; decide before making the repo public whether to switch to the GitHub noreply address.

## 2026-12-23: owner decisions
- Approved: MPL-2.0 transitive dev deps (certifi, pathspec); use of installed Llama 3.2 models; SQLModel for Phase 1; push to private repo.
- Still open: exact name for the MIT LICENSE (asked again).
- MIT LICENSE created for "Gerson Barrientos" (text matches GitHub's official MIT template).

## Phase 1: TodoCorp app - APPROVED (2026-12-23)

### Built
- `todocorp/` is now a **standalone uv project** (own `pyproject.toml`, `uv.lock`, `.venv`). Why: agents will get a copy of only this folder, so they can never see `benchmark/` (hidden tests, reference solutions, planted-issue list). The Phase 0 placeholders `todocorp/__init__.py` and its smoke test were removed.
- FastAPI + SQLModel + SQLite app: lists and tasks CRUD, task filters (`list_id`, `completed`), list summary, health check, uniform error format.
- `todocorp/CONVENTIONS.md`, `todocorp/README.md`, hand-written fake seed data (`make seed`).
- 32 visible tests (in-memory SQLite, no network).
- Planted issues (2 bugs, 1 missing test, 1 N+1 query, 1 messy module) documented only in `benchmark/PLANTED_ISSUES.md`. Both bugs were confirmed against the running server on 2026-12-23.
- Root `make check` now also runs TodoCorp's ruff, mypy and pytest, and the license check scans TodoCorp's environment too. CI syncs both projects.

### New dependencies (licenses checked on PyPI, 2026-12-23)
fastapi 0.168.4 (MIT), uvicorn 0.58.0 (BSD-3-Clause), sqlmodel 0.0.51 (MIT), httpx2 2.18.1 (BSD-3-Clause, dev only, for FastAPI's TestClient; replaced httpx 0.29.0 on 2026-12-23 at owner request after a Starlette deprecation warning). Transitive ones all pass the license check.

### Open questions / flags
- Size: app + tests = 817 lines, below the spec's "about 1,000-1,500". Owner decided 2026-12-23: keep it small; tickets add the features.
- Switched `httpx` to `httpx2` (owner approved 2026-12-23); the deprecation warning is gone.
- Timestamps come back from SQLite without a time zone; fine for now, may matter for a due-date ticket.

## Phase 2: Tickets, hidden tests, grader - done; owner moved on to Phase 3 (2026-12-23)

### Built
- 20 tickets in `tickets/` (levels 5/5/4/3/3), titles approved by the owner on 2026-12-23.
- Hidden tests for 17 tickets (85 tests; 84 until 2026-12-23, when TODO-007 gained a non-ASCII case), mutation grading for TODO-003, decision grading for TODO-019 and TODO-020. Design in `benchmark/README.md`.
- Reference solutions for all 20 (18 code overlays + 2 decision records). All 18 code references pass TodoCorp's ruff, format and mypy strict (`make references`).
- `benchmark/grader.py` with a pluggable test runner. Only `LocalTrustedRunner` exists so far, and it is used only on our own code.
- Honesty test in `make check`: starting code 0/20, references 20/20.
- 6th planted issue (blank list names) documented; owner approved 2026-12-23; it needed no code change.

### Decisions (owner approved 2026-12-23)
- Judgment tickets graded on the decision record; test-writing ticket graded by mutation; refactor ticket graded by a typed `ListSummary` response, unchanged JSON, a query limit and a clean module.
- TODO-015 reference uses `hashlib.scrypt` (standard library), no new dependency.
- New root dependency PyYAML 6.0.5 (MIT) to read tickets; dev dependency types-PyYAML (Apache-2.0) for mypy.

### Lessons / things verified
- SQLModel's `Field(regex=...)` is accepted but silently **ignored** (the pattern never reaches the schema); found because the TODO-015 reference failed its hidden test. References use Pydantic `field_validator` instead. Agents may hit the same trap.
- A first version of a TODO-007 hidden test passed on the starting code by accident; found by counting passing hidden tests on the start, then tightened.
- Reference solutions do not add their own visible tests (except TODO-003, which is about tests). They prove the tickets are solvable; they are not shown to agents.

## Phase 3: Claude Code subagent trial - APPROVED (2026-12-23)

### Done so far
- Read the current docs: https://code.claude.com/docs/en/sub-agents and https://code.claude.com/docs/en/hooks (2026-12-23). Format: Markdown + YAML frontmatter in `.claude/agents/`; `name` and `description` required. Frontmatter cannot restrict paths, so each trial agent carries a `PreToolUse` hook (`.claude/hooks/agent_guard.py`) that blocks file access outside `.agent-workspaces/` and any Bash command except the Docker sandbox checker. Some hook input field names came back only as a docs summary, so the guard fails closed and denies any call it cannot verify. Unit-tested in `tests/test_agent_guard.py`.
- Four subagents: todocorp-manager, -developer, -tester, -reviewer (`model: inherit`).
- Sandbox files written, NOT built or run yet: `sandbox/Dockerfile` (python:3.12.16-slim-trixie, pinned deps, non-root), `scripts/sandbox_check.sh` (no network, read-only mount, 1 CPU, 1 GB, no capabilities).

- Owner approved (2026-12-23): Docker Desktop (free tier; owner: "everything is free, I don't want to pay anything"), building the sandbox from the official python image, a Docker grader runner, and the trial on TODO-001, TODO-007, TODO-011.
- Docker Desktop started; image `todocorp-sandbox:dev` built (315 MB; 32 hash-pinned packages from `sandbox/requirements.txt`, exported from `todocorp/uv.lock`). Self-test: checker PASS on starting code; container has no network (URLError), runs as uid 10001, cannot write the workspace, cannot see /Users.
- `DockerRunner` added to the grader. `python -m benchmark.grader workspace <ticket> <path>` grades agent code and always uses Docker. Docker runner result matches the local one: start 0/20, reference 20/20.
- Trial workspaces created (git-ignored): `.agent-workspaces/trial-TODO-001`, `-TODO-007`, `-TODO-011`, each its own git repo, branch `trial/<ticket>` off "Starting code".

### Trial (2026-12-23)
- Guard live test found it blocked the agents' own replies; fixed. Also closed two holes (`.git/` writes, copied sandbox script).
- TODO-001, 007, 011: all passed hidden and visible tests in one round, all approved 5/5. A learning trial, not benchmark numbers.
- Logs: `benchmark/results/phase3-trial/`. Lessons: `docs/LESSONS.md`.
- Trial code stays on the `trial/<ticket>` branches inside `.agent-workspaces/` (git-ignored, local only). Nothing from it was merged into `todocorp/`.

### Open questions / known limits
- Fixed (owner approved 2026-12-23): the TODO-007 reference was ASCII-only for case-insensitive search. It now matches with `str.casefold`, a new hidden test covers accented letters, and the trial solution was re-graded: still passes.
- The retry loop, escalation, ask and refuse paths were not exercised.
- The corrected `tester.md` has not been re-run.

### Facts about outside services (checked 2026-12-23)
- Docker Desktop license (https://docs.docker.com/subscription/desktop-license/, no date shown on the page): free for "Small businesses (fewer than 250 employees AND less than $10 million in annual revenue)", "Personal use", "Education", "Non-commercial open source projects"; paid for larger organisations, government and commercial use beyond those limits. Whether this project fits is the owner's call (B2: no legal decisions by Claude). Colima is the open-source alternative.
- Official python image (https://hub.docker.com/_/python): tag `3.12-slim` listed (currently 3.12.16, Debian trixie). The page says the image contains other software under other licenses and that complying with them is the image user's responsibility. We do not distribute the image; users build it locally from `sandbox/Dockerfile`.

## Phase 4: Orchestrator v1 - in progress (2026-12-23)

### Built
- `agentteam/`: Ollama and fake providers, workspace file limits, command allowlist, per-run git repo with a worktree, ticket board, Developer (search/replace edits), Tester (plain code, no model), Reviewer, 3-round loop with escalation, CLI `python -m agentteam run|status|approve`.
- Owner decisions: no LangGraph yet (decide in Phase 5; it would add MPL-2.0 runtime packages `certifi` and `meteorjson`); Claude provider deferred (costs money).
- Each run copies `todocorp/` into its own repo, so `approve` never changes the benchmark's starting code.

### Status: exit criterion NOT met
- No ticket has gone through on Ollama yet. See `benchmark/results/phase4/`.
- Blocked: Docker Desktop stopped working during run 2 ("unable to start"), with about 7.9 GB of swap in use. Memory pressure from model plus Docker is the suspected cause, not proven. The provider now unloads the model after each reply; not yet tried with Docker.
- `llama3.2:3b` wrote unusable edits in run 1. A larger permissive model (`qwen2.5-coder:7b`, Apache-2.0, 4.7 GB) is an option but is untested and tight on 8 GB.


## 2026-12-23: repository made public (owner request)
- Commit emails were rewritten to the GitHub no-reply address before publishing. Commit hashes
  changed. A bundle of the old history is in `.agent-workspaces/backup/` (git-ignored).
- The earlier repo was renamed to `todocorp-agent-team-old-private` and stays private, so the old
  commits are not reachable from the public one. Nothing was deleted.
- Open before a release: search the official USPTO database for "TodoCorp" (a web search on
  2026-12-23 found no company with that name; the database itself was not searched), and read and
  link the Llama license terms (`docs/MODELS.md`).

## 2026-12-23: Phase 4 run 3 (exit criterion still not met)
- TODO-001 on `llama3.2:3b` escalated after 3 rounds; Docker stayed healthy. Log in
  `benchmark/results/phase4/TODO-001-run3.json`. Nothing was approved.
- Open question for the owner: download `qwen2.5-coder:7b` (Apache-2.0) and try it.

## 2026-12-23: Phase 4 run 4 stopped; where to resume
- TODO-001 on `qwen2.5-coder:7b` (downloaded with owner approval) recorded no model reply. The Mac
  slowed badly and restarted; the cause was not confirmed, memory pressure is the likely one. The
  owner asked to stop. This answers the open question above: do not run this model on the 8 GB Mac.
- Owner is concerned about the Mac's capacity: do not start Ollama models or Docker there without
  telling them first. They may continue on another computer.
- Phase 4 exit criterion still NOT met.
- Next options: improve the harness so a bad edit cannot leave a file broken (testable with the
  fake provider, no model needed); run on a machine with more memory.
