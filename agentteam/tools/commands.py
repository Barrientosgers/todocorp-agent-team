"""The only way the orchestrator starts a process. Anything not on the allowlist is refused."""

import subprocess
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
SANDBOX_SCRIPT = str(PROJECT / "scripts" / "sandbox_check.sh")
GIT_SUBCOMMANDS = {"init", "add", "commit", "diff", "worktree", "merge", "status", "log"}
# Never run hooks: nothing inside a run's repository may execute on the host.
# Run repositories are throwaway, so commits in them use a fixed agent identity. This also works
# on machines with no git identity set up, such as CI.
GIT = [
    "git",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "user.name=TodoCorp Agent",
    "-c",
    "user.email=agent@todocorp.invalid",
]


class DisallowedCommand(Exception):
    pass


def check_allowed(argv: list[str]) -> None:
    if argv and argv[0] == SANDBOX_SCRIPT and len(argv) == 2:
        return
    if argv[: len(GIT)] == GIT and len(argv) > len(GIT) and argv[len(GIT)] in GIT_SUBCOMMANDS:
        return
    raise DisallowedCommand(f"not on the allowlist: {argv}")


def run(argv: list[str], cwd: Path, timeout_s: int = 600) -> subprocess.CompletedProcess[str]:
    check_allowed(argv)
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout_s)


def git(cwd: Path, *args: str) -> str:
    proc = run([*GIT, *args], cwd)
    if proc.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {proc.stderr.strip()}")
    return proc.stdout
