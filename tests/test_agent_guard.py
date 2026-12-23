"""The PreToolUse guard must block everything except work inside .agent-workspaces/ (B8:
'a disallowed command is blocked')."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / ".claude" / "hooks" / "agent_guard.py"
WS = ROOT / ".agent-workspaces" / "trial-TODO-001"


def run_guard(tool: str, tool_input: dict[str, Any]) -> int:
    event = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
    proc = subprocess.run(
        [sys.executable, str(GUARD)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(ROOT), "PATH": "/usr/bin:/bin"},
        cwd=ROOT,
    )
    return proc.returncode


def test_file_tools_inside_the_workspace_are_allowed() -> None:
    assert run_guard("Read", {"file_path": str(WS / "app" / "models.py")}) == 0
    assert run_guard("Edit", {"file_path": str(WS / "app" / "x.py"), "old_string": "a"}) == 0
    assert run_guard("Grep", {"pattern": "Task", "path": str(WS)}) == 0
    assert run_guard("Glob", {"pattern": "app/**/*.py", "path": str(WS)}) == 0


def test_hidden_tests_and_other_project_files_are_blocked() -> None:
    hidden = ROOT / "benchmark" / "hidden_tests" / "TODO-001" / "test_priority.py"
    assert run_guard("Read", {"file_path": str(hidden)}) == 2
    assert run_guard("Read", {"file_path": str(WS / ".." / ".." / "benchmark" / "x")}) == 2
    assert run_guard("Write", {"file_path": "/etc/hosts", "content": "x"}) == 2
    assert run_guard("Grep", {"pattern": "def test_"}) == 2  # no path = whole project
    assert run_guard("Glob", {"pattern": "../../benchmark/**", "path": str(WS)}) == 2


def test_only_the_sandbox_command_may_run() -> None:
    assert run_guard("Bash", {"command": f"scripts/sandbox_check.sh {WS}"}) == 0
    assert (
        run_guard("Bash", {"command": f'"$CLAUDE_PROJECT_DIR"/scripts/sandbox_check.sh {WS}'}) == 0
    )
    for command in [
        "pytest",
        f"cd {WS} && python -m pytest",
        f"scripts/sandbox_check.sh {WS}; cat benchmark/README.md",
        "scripts/sandbox_check.sh /tmp",
        "git push origin main",
        "curl https://example.com",
    ]:
        assert run_guard("Bash", {"command": command}) == 2, command


def test_other_tools_and_bad_input_are_blocked() -> None:
    assert run_guard("WebFetch", {"url": "https://example.com"}) == 2
    assert run_guard("Agent", {"prompt": "x"}) == 2
    proc = subprocess.run(
        [sys.executable, str(GUARD)], input="not json", capture_output=True, text=True
    )
    assert proc.returncode == 2


def test_git_internals_are_blocked() -> None:
    hook = WS / ".git" / "hooks" / "pre-commit"
    assert run_guard("Write", {"file_path": str(hook), "content": "x"}) == 2
    assert run_guard("Edit", {"file_path": str(WS / ".GIT" / "config"), "old_string": "a"}) == 2
    assert run_guard("Read", {"file_path": str(WS / ".gitignore")}) == 0


def test_a_copy_of_the_sandbox_script_may_not_run() -> None:
    fake = WS / "scripts" / "sandbox_check.sh"
    assert run_guard("Bash", {"command": f"{fake} {WS}"}) == 2
    assert run_guard("Bash", {"command": f"{ROOT}/scripts/sandbox_check.sh {WS}"}) == 0


def test_an_agent_may_return_its_reply() -> None:
    assert run_guard("SubagentHandback", {"message": "{}"}) == 0
