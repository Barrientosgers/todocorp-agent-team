# Progress log

## Phase 0: Setup and machine check - awaiting approval (2026-12-22)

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
