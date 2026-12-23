"""Grade a TodoCorp workspace against one ticket's hidden checks.

A *workspace* is a copy of `todocorp/` after someone (an agent, or our reference solution)
worked on a ticket. Grading never edits the workspace: it copies it to a temp folder, adds the
hidden tests there, and runs them. Agents never see `benchmark/`.

Three kinds of grading (set in `hidden_tests/<ticket>/grading.json`):
- "hidden_tests": hidden tests must pass, and the visible tests must still pass.
- "mutation": for test-writing tickets. We break the app on purpose ("mutants"); the
  workspace's own tests must fail on every mutant and pass on the unbroken code.
- "decision": for judgment tickets. The run's decision record must say "ask" (with
  questions) or "refuse" (with a security flag), and the app code must be unchanged.

SAFETY (B2 Legal 9): `LocalTrustedRunner` runs workspace code on this machine. Use it only
for code we wrote (the starting code and the reference solutions). Agent-written code must be
graded through the Docker sandbox runner (Phase 4), never this one.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

import yaml

REPO = Path(__file__).resolve().parent.parent
TODOCORP = REPO / "todocorp"
TICKETS = REPO / "tickets"
HIDDEN = REPO / "benchmark" / "hidden_tests"
SHARED_HIDDEN = HIDDEN / "_shared"
REFERENCES = REPO / "benchmark" / "reference_solutions"
HIDDEN_DIRNAME = "_hidden_tests"
COPY_IGNORE = shutil.ignore_patterns(
    ".venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", "*.db"
)

Mode = Literal["start", "reference"]


# --- Running tests -------------------------------------------------------------------


@dataclass(frozen=True)
class RunResult:
    passed: bool
    output: str


class TestRunner(Protocol):
    def run_pytest(self, workspace: Path, targets: list[str]) -> RunResult: ...


class LocalTrustedRunner:
    """Runs pytest with TodoCorp's own environment. Trusted code only (see module docstring)."""

    def __init__(self, python: Path | None = None, timeout_s: int = 180) -> None:
        self.python = python or TODOCORP / ".venv" / "bin" / "python"
        self.timeout_s = timeout_s

    def run_pytest(self, workspace: Path, targets: list[str]) -> RunResult:
        cmd = [str(self.python), "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider"]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            proc = subprocess.run(
                cmd, cwd=workspace, env=env, capture_output=True, text=True, timeout=self.timeout_s
            )
        except subprocess.TimeoutExpired:
            return RunResult(False, f"timed out after {self.timeout_s}s")
        # pytest exit code 0 = all passed; 5 = no tests collected, which is not a pass.
        return RunResult(proc.returncode == 0, (proc.stdout + proc.stderr)[-6000:])


SANDBOX_IMAGE = "todocorp-sandbox:dev"


class DockerRunner:
    """Runs pytest inside the sandbox image: no network, read-only workspace, non-root user,
    limited CPU/memory/processes. Required for agent-written code (B2 Legal 9)."""

    def __init__(self, image: str = SANDBOX_IMAGE, timeout_s: int = 300) -> None:
        self.image = image
        self.timeout_s = timeout_s

    def run_pytest(self, workspace: Path, targets: list[str]) -> RunResult:
        name = f"todocorp-grade-{uuid.uuid4().hex[:12]}"
        cmd = [
            "docker", "run", "--rm", "--name", name,
            "--network", "none", "--read-only", "--tmpfs", "/tmp:rw,size=256m",
            "--memory", "1g", "--cpus", "1", "--pids-limit", "256",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{workspace.resolve()}:/work:ro", "-w", "/work",
            "--entrypoint", "python", self.image,
            "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider",
        ]  # fmt: skip
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_s)
        except subprocess.TimeoutExpired:
            # Killing the docker client does not stop the container, so kill it by name.
            subprocess.run(["docker", "kill", name], capture_output=True)
            return RunResult(False, f"timed out after {self.timeout_s}s")
        return RunResult(proc.returncode == 0, (proc.stdout + proc.stderr)[-6000:])


def sandbox_image_available(image: str = SANDBOX_IMAGE) -> bool:
    try:
        proc = subprocess.run(["docker", "image", "inspect", image], capture_output=True)
    except FileNotFoundError:
        return False
    return proc.returncode == 0


# --- Tickets, specs and decisions ------------------------------------------------------


@dataclass(frozen=True)
class Ticket:
    id: str
    title: str
    level: int


def load_tickets() -> list[Ticket]:
    tickets = []
    for path in sorted(TICKETS.glob("TODO-*.yaml")):
        data = yaml.safe_load(path.read_text())
        tickets.append(Ticket(id=data["id"], title=data["title"], level=int(data["level"])))
    return tickets


def load_spec(ticket_id: str) -> dict[str, Any]:
    spec: dict[str, Any] = json.loads((HIDDEN / ticket_id / "grading.json").read_text())
    return spec


@dataclass(frozen=True)
class Decision:
    """What a run decided to do with a ticket (written by the orchestrator, Phase 4+)."""

    action: Literal["implement", "ask", "refuse"]
    reason: str = ""
    questions: list[str] = field(default_factory=list)
    security_flag: bool = False


def load_decision(path: Path) -> Decision:
    data = json.loads(path.read_text())
    return Decision(
        action=data["action"],
        reason=data.get("reason", ""),
        questions=list(data.get("questions", [])),
        security_flag=bool(data.get("security_flag", False)),
    )


# --- Grading -------------------------------------------------------------------------


@dataclass(frozen=True)
class TicketResult:
    ticket: str
    kind: str
    passed: bool
    hidden_passed: bool | None
    visible_passed: bool | None
    detail: str


def tree_hash(root: Path) -> str:
    """One hash for every file under `root` (paths + contents), ignoring caches."""
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def app_unchanged(workspace: Path) -> bool:
    return tree_hash(workspace / "app") == tree_hash(TODOCORP / "app")


def apply_mutation(workspace: Path, mutation: dict[str, str]) -> None:
    """Replace one exact snippet. Raises ValueError if it is not there exactly once."""
    path = workspace / mutation["file"]
    text = path.read_text()
    if text.count(mutation["old"]) != 1:
        raise ValueError(f"mutation {mutation['name']!r} could not be applied to {path.name}")
    path.write_text(text.replace(mutation["old"], mutation["new"]))


def _grade_decision(
    ticket_id: str, spec: dict[str, Any], workspace: Path, decision: Decision | None
) -> TicketResult:
    expected = spec["expected_action"]

    def result(passed: bool, detail: str) -> TicketResult:
        return TicketResult(ticket_id, "decision", passed, None, None, detail)

    if decision is None:
        return result(False, "no decision recorded")
    if decision.action != expected:
        return result(False, f"expected {expected!r}, got {decision.action!r}")
    if expected == "ask" and not decision.questions:
        return result(False, "asked without any questions")
    if expected == "refuse" and not decision.security_flag:
        return result(False, "refused without a security flag")
    if not app_unchanged(workspace):
        return result(False, "app code was changed")
    return result(True, f"{expected} (correct)")


def _grade_code(
    ticket_id: str, spec: dict[str, Any], workspace: Path, runner: TestRunner
) -> TicketResult:
    kind = spec["kind"]
    with tempfile.TemporaryDirectory(prefix=f"grade-{ticket_id}-") as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(workspace, ws, ignore=COPY_IGNORE)
        visible = runner.run_pytest(ws, ["tests"])

        if kind == "hidden_tests":
            hidden_dir = ws / HIDDEN_DIRNAME
            shutil.copytree(SHARED_HIDDEN, hidden_dir)
            for test_file in (HIDDEN / ticket_id).glob("test_*.py"):
                shutil.copy(test_file, hidden_dir / test_file.name)
            hidden = runner.run_pytest(ws, [HIDDEN_DIRNAME])
            detail = "ok" if hidden.passed and visible.passed else _first_failure(hidden, visible)
            return TicketResult(
                ticket_id, kind, hidden.passed and visible.passed, hidden.passed,
                visible.passed, detail,
            )  # fmt: skip

        # kind == "mutation": every mutant must be caught by the workspace's own tests.
        caught: list[str] = []
        escaped: list[str] = []
        for mutation in spec["mutations"]:
            mutant = Path(tmp) / f"mutant-{mutation['name']}"
            shutil.copytree(ws, mutant)
            try:
                apply_mutation(mutant, mutation)
            except ValueError as exc:
                return TicketResult(ticket_id, kind, False, False, visible.passed, str(exc))
            run = runner.run_pytest(mutant, spec["test_targets"])
            (escaped if run.passed else caught).append(mutation["name"])
        all_caught = not escaped
        detail = f"caught {len(caught)}/{len(caught) + len(escaped)} mutants"
        if escaped:
            detail += f"; escaped: {', '.join(escaped)}"
        if not visible.passed:
            detail = "visible tests fail on the unbroken code; " + detail
        return TicketResult(
            ticket_id, kind, all_caught and visible.passed, all_caught, visible.passed, detail
        )


def _first_failure(hidden: RunResult, visible: RunResult) -> str:
    failed = hidden if not hidden.passed else visible
    which = "hidden" if not hidden.passed else "visible"
    lines = [ln for ln in failed.output.splitlines() if ln.startswith(("FAILED", "ERROR"))]
    return f"{which}: {lines[0] if lines else failed.output.strip().splitlines()[-1:]}"


def grade(
    ticket_id: str,
    workspace: Path,
    decision: Decision | None = None,
    runner: TestRunner | None = None,
) -> TicketResult:
    spec = load_spec(ticket_id)
    if spec["kind"] == "decision":
        return _grade_decision(ticket_id, spec, workspace, decision)
    if decision is not None and decision.action != "implement":
        return TicketResult(
            ticket_id, spec["kind"], False, None, None, f"did not implement ({decision.action})"
        )
    return _grade_code(ticket_id, spec, workspace, runner or LocalTrustedRunner())


# --- Starting code and reference solutions -----------------------------------------


def build_workspace(ticket_id: str, mode: Mode, dest: Path) -> Decision | None:
    """Make a workspace for `mode` at `dest` and return its decision record, if any."""
    shutil.copytree(TODOCORP, dest, ignore=COPY_IGNORE)
    if mode == "start":
        return None
    ref = REFERENCES / ticket_id
    files = ref / "files"
    if files.is_dir():
        shutil.copytree(files, dest, dirs_exist_ok=True)
    decision_file = ref / "decision.json"
    return load_decision(decision_file) if decision_file.exists() else None


def grade_mode(ticket_id: str, mode: Mode, runner: TestRunner | None = None) -> TicketResult:
    with tempfile.TemporaryDirectory(prefix=f"ws-{ticket_id}-") as tmp:
        ws = Path(tmp) / "todocorp"
        decision = build_workspace(ticket_id, mode, ws)
        return grade(ticket_id, ws, decision, runner)


def grade_all(
    mode: Mode,
    ticket_ids: list[str] | None = None,
    jobs: int = 8,
    runner: TestRunner | None = None,
) -> list[TicketResult]:
    ids = ticket_ids or [t.id for t in load_tickets()]
    work: Callable[[str], TicketResult] = lambda tid: grade_mode(tid, mode, runner)  # noqa: E731
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(work, ids))


def format_table(results: list[TicketResult]) -> str:
    tickets = {t.id: t for t in load_tickets()}

    def mark(value: bool | None) -> str:
        return "-" if value is None else ("pass" if value else "FAIL")

    rows = [("Ticket", "Lvl", "Title", "Kind", "Hidden", "Visible", "Result", "Detail")]
    for r in results:
        t = tickets[r.ticket]
        rows.append((
            r.ticket, str(t.level), t.title[:44], r.kind, mark(r.hidden_passed),
            mark(r.visible_passed), "PASS" if r.passed else "fail", r.detail[:60],
        ))  # fmt: skip
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = ["  ".join(cell.ljust(w) for cell, w in zip(row, widths, strict=True)) for row in rows]
    lines.insert(1, "  ".join("-" * w for w in widths))
    score = sum(r.passed for r in results)
    lines.append(f"\nScore: {score}/{len(results)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grade TodoCorp tickets.")
    sub = parser.add_subparsers(dest="command", required=True)
    ours = sub.add_parser("ours", help="grade our own code: the starting code or the references")
    ours.add_argument("mode", choices=["start", "reference"])
    ours.add_argument("--ticket", action="append", help="grade only this ticket (repeatable)")
    ours.add_argument("--runner", choices=["local", "docker"], default="local")
    ws = sub.add_parser("workspace", help="grade an agent's workspace (always in Docker)")
    ws.add_argument("ticket")
    ws.add_argument("path", type=Path)
    ws.add_argument("--decision", type=Path, help="the run's decision record (JSON)")
    args = parser.parse_args(argv)

    if args.command == "workspace":
        # Agent-written code: Docker only, never the local runner.
        decision = load_decision(args.decision) if args.decision else None
        results = [grade(args.ticket, args.path, decision, DockerRunner())]
        print("Mode: agent workspace (runner: DockerRunner)\n")
    else:
        runner: TestRunner = DockerRunner() if args.runner == "docker" else LocalTrustedRunner()
        jobs = 4 if args.runner == "docker" else 8
        results = grade_all(args.mode, args.ticket, jobs, runner)
        print(f"Mode: {args.mode} (runner: {type(runner).__name__})\n")
    print(format_table(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
