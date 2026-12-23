"""PreToolUse guard for the TodoCorp trial subagents (B2 Legal 9, and keeping hidden tests hidden).

Claude Code runs this before every tool call a trial subagent makes. It reads the hook input
(JSON on stdin) and exits with code 2 to BLOCK the call; stderr is shown to the agent.

Rules:
- File tools (Read, Edit, Write, Glob, Grep, NotebookEdit) may only touch paths inside
  `.agent-workspaces/` of this project. A missing path is denied, because Glob and Grep would
  otherwise search the whole project, which contains benchmark/ (hidden tests and answers).
  Anything inside a `.git` directory is denied: the main session runs git on the host, so an
  agent-written hook or config there would execute outside the sandbox.
- Bash may only run the sandbox checker: `scripts/sandbox_check.sh <workspace>`, which runs
  the tools inside Docker with no network. Nothing an agent wrote ever runs on the host.
- `SubagentHandback` is allowed: it is how a subagent returns its reply to the main session.
- Any other tool is denied.

Fail closed: if the input cannot be understood, the call is blocked.
Standard library only, and Python 3.9 compatible (macOS system python runs it).
"""

import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
WORKSPACES = (PROJECT / ".agent-workspaces").resolve()
FILE_TOOLS = {"Read", "Edit", "Write", "Glob", "Grep", "NotebookEdit"}
REPLY_TOOL = "SubagentHandback"
PATH_KEYS = ("file_path", "path", "notebook_path")
SANDBOX_SCRIPT = "scripts/sandbox_check.sh"
SANDBOX_CMD = re.compile(
    r"^(?:\"?\$CLAUDE_PROJECT_DIR\"?/|"
    + re.escape(f"{PROJECT}/")
    + r")?"
    + re.escape(SANDBOX_SCRIPT)
    + r" ([A-Za-z0-9_./-]+)$"
)


def block(reason: str) -> None:
    sys.stderr.write(f"Blocked by agent_guard: {reason}\n")
    sys.exit(2)


def inside_workspaces(raw: str) -> bool:
    path = Path(os.path.expanduser(raw))
    if not path.is_absolute():
        path = Path.cwd() / path
    try:
        relative = path.resolve().relative_to(WORKSPACES)
    except ValueError:
        return False
    # macOS file names ignore case, so ".GIT" is the same directory as ".git".
    return ".git" not in (part.lower() for part in relative.parts)


def check_file_tool(tool: str, tool_input: dict) -> None:
    paths = [tool_input[k] for k in PATH_KEYS if isinstance(tool_input.get(k), str)]
    if not paths:
        block(f"{tool} needs an explicit path inside {WORKSPACES}")
    for raw in paths:
        if not inside_workspaces(raw):
            block(f"{tool} may only use paths inside {WORKSPACES}, not {raw}")
    for key in ("pattern", "glob"):
        value = tool_input.get(key)
        if tool == "Glob" and isinstance(value, str) and (value.startswith("/") or ".." in value):
            block("Glob patterns must be relative and stay inside the workspace")


def check_bash(tool_input: dict) -> None:
    command = str(tool_input.get("command", "")).strip()
    match = SANDBOX_CMD.match(command)
    if not match or not inside_workspaces(match.group(1)) or ".." in match.group(1):
        block("the only allowed command is `scripts/sandbox_check.sh <path in .agent-workspaces>`")


def main() -> None:
    try:
        event = json.load(sys.stdin)
        tool = event["tool_name"]
        tool_input = event.get("tool_input") or {}
        assert isinstance(tool_input, dict)
    except Exception:  # fail closed on anything unexpected
        block("could not read the hook input")
    if tool in FILE_TOOLS:
        check_file_tool(tool, tool_input)
    elif tool == "Bash":
        check_bash(tool_input)
    elif tool == REPLY_TOOL:
        pass
    else:
        block(f"tool {tool} is not allowed for trial agents")
    sys.exit(0)


if __name__ == "__main__":
    main()
