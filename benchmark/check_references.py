"""Check that every reference solution meets TodoCorp's own quality bar (ruff, format, mypy).

The grader proves the references are *correct*; this proves they are *clean*, so a reference
never shows agents a lower standard than CONVENTIONS.md asks for. Also lints the hidden tests.
Runs our own trusted code only (see the safety note in grader.py).
"""

import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from benchmark.grader import HIDDEN, REFERENCES, TODOCORP, build_workspace

PYTHON = str(TODOCORP / ".venv" / "bin" / "python")
CHECKS = [
    [PYTHON, "-m", "ruff", "check", "."],
    [PYTHON, "-m", "ruff", "format", "--check", "."],
    [PYTHON, "-m", "mypy"],
]


def check_reference(ticket_id: str) -> list[str]:
    problems = []
    with tempfile.TemporaryDirectory(prefix=f"refcheck-{ticket_id}-") as tmp:
        ws = Path(tmp) / "todocorp"
        build_workspace(ticket_id, "reference", ws)
        for cmd in CHECKS:
            proc = subprocess.run(cmd, cwd=ws, capture_output=True, text=True)
            if proc.returncode != 0:
                problems.append(f"{ticket_id}: {' '.join(cmd[2:])}\n{proc.stdout}{proc.stderr}")
    return problems


def check_hidden_tests() -> list[str]:
    cmd = [PYTHON, "-m", "ruff", "check", "--config", "pyproject.toml", str(HIDDEN)]
    proc = subprocess.run(cmd, cwd=TODOCORP, capture_output=True, text=True)
    fmt = [PYTHON, "-m", "ruff", "format", "--check", "--config", "pyproject.toml", str(HIDDEN)]
    proc_fmt = subprocess.run(fmt, cwd=TODOCORP, capture_output=True, text=True)
    return [f"hidden tests: {p.stdout}{p.stderr}" for p in (proc, proc_fmt) if p.returncode != 0]


def main() -> int:
    ids = sorted(p.name for p in REFERENCES.iterdir() if (p / "files").is_dir())
    with ThreadPoolExecutor(max_workers=8) as pool:
        problems = [msg for msgs in pool.map(check_reference, ids) for msg in msgs]
    problems += check_hidden_tests()
    for msg in problems:
        print(msg)
    print(
        f"Checked {len(ids)} reference solutions and the hidden tests: "
        f"{'OK' if not problems else f'{len(problems)} problem(s)'}."
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
