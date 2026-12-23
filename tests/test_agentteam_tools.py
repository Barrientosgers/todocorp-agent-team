"""Workspace limits, the command allowlist and worktrees."""

from pathlib import Path

import pytest

from agentteam.tools import commands
from agentteam.tools.git import (
    commit_all,
    create_worktree,
    diff_from_main,
    merge_into_main,
    remove_worktree,
)
from agentteam.tools.workspace import Workspace, WorkspaceError


@pytest.fixture
def workspace(tmp_path: Path) -> Workspace:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "x.py").write_text("a = 1\nb = 1\n")
    return Workspace(tmp_path)


def test_edit_replaces_one_occurrence_and_appends(workspace: Workspace) -> None:
    workspace.edit("app/x.py", "a = 1", "a = 2")
    workspace.edit("app/x.py", "", "c = 3")
    assert workspace.read("app/x.py") == "a = 2\nb = 1\n\n\nc = 3\n"


@pytest.mark.parametrize("search", ["= 1", "missing"])
def test_ambiguous_or_missing_search_is_refused(workspace: Workspace, search: str) -> None:
    with pytest.raises(WorkspaceError):
        workspace.edit("app/x.py", search, "z")


@pytest.mark.parametrize(
    "path", ["../evil.py", "/etc/hosts", "pyproject.toml", "app/../pyproject.toml", ".git/config"]
)
def test_writes_outside_the_allowed_places_are_refused(workspace: Workspace, path: str) -> None:
    with pytest.raises(WorkspaceError):
        workspace.write(path, "x")


@pytest.mark.parametrize(
    "argv",
    [
        ["rm", "-rf", "/"],
        ["python", "-c", "1"],
        ["git", "push"],
        [*commands.GIT, "push", "origin", "main"],
        [*commands.GIT],
        [commands.SANDBOX_SCRIPT, "a", "b"],
    ],
)
def test_disallowed_commands_are_blocked(argv: list[str], tmp_path: Path) -> None:
    with pytest.raises(commands.DisallowedCommand):
        commands.run(argv, tmp_path)


def test_worktree_lifecycle(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.txt").write_text("one\n")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    work = create_worktree(source, run_dir, "agent/T-1")
    (work / "a.txt").write_text("two\n")
    commit_all(work, "change")
    assert "+two" in diff_from_main(work)
    assert (run_dir / "repo" / "a.txt").read_text() == "one\n"
    merge_into_main(run_dir, "agent/T-1")
    assert (run_dir / "repo" / "a.txt").read_text() == "two\n"
    remove_worktree(run_dir)
    assert not work.exists()
    assert (source / "a.txt").read_text() == "one\n"


def test_literal_newlines_are_converted_only_to_make_a_match(workspace: Workspace) -> None:
    workspace.edit("app/x.py", "a = 1\\nb = 1", "a = 2\\nb = 2")
    assert workspace.read("app/x.py") == "a = 2\nb = 2\n"
    workspace.edit("app/x.py", "b = 2", 'b = "x\\ny"')  # matches as sent: keep the escape
    assert workspace.read("app/x.py") == 'a = 2\nb = "x\\ny"\n'
