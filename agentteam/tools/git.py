"""One throwaway git repository per run, with the agent working in its own worktree.

A worktree is a second working copy of a repository, checked out on its own branch. The run
repository is built from a copy of `todocorp/` only, so agents never see the benchmark, and
approving a run never changes the benchmark's starting code.
"""

import shutil
from pathlib import Path

from agentteam.tools.commands import git

IGNORED = shutil.ignore_patterns(
    ".venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", "*.db", ".git"
)


def create_worktree(source: Path, run_dir: Path, branch: str) -> Path:
    repo, work = run_dir / "repo", run_dir / "work"
    shutil.copytree(source, repo, ignore=IGNORED)
    git(repo, "init", "--quiet", "--initial-branch=main")
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", "Starting code")
    git(repo, "worktree", "add", "--quiet", "-b", branch, str(work))
    return work


def commit_all(work: Path, message: str) -> None:
    git(work, "add", "-A")
    git(work, "commit", "--quiet", "--allow-empty", "-m", message)


def diff_from_main(work: Path) -> str:
    return git(work, "diff", "main", "HEAD")


def merge_into_main(run_dir: Path, branch: str) -> None:
    git(run_dir / "repo", "merge", "--no-ff", "--quiet", "-m", f"Merge {branch}", branch)


def remove_worktree(run_dir: Path) -> None:
    git(run_dir / "repo", "worktree", "remove", "--force", str(run_dir / "work"))
