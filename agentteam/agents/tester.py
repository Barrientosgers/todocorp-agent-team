"""Tester: plain code, no model. The sandbox's exit code decides pass or fail."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from agentteam.tools import commands

MAX_REPORT_CHARS = 4000


class HarnessError(Exception):
    """The checks could not run. A human problem, never something for the Developer to fix."""


@dataclass(frozen=True)
class TestReport:
    __test__: ClassVar[bool] = False  # not a pytest test class, despite the name

    passed: bool
    output: str

    def feedback(self) -> str:
        """The end of the output, where failures are summarized."""
        return self.output[-MAX_REPORT_CHARS:]


def run_checks(workspace: Path) -> TestReport:
    try:
        proc = commands.run([commands.SANDBOX_SCRIPT, str(workspace)], commands.PROJECT)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise HarnessError(f"the sandbox did not finish: {error}") from error
    output = proc.stdout + proc.stderr
    if proc.returncode == 0 and "SANDBOX CHECK: PASS" in proc.stdout:
        return TestReport(True, output)
    if "SANDBOX CHECK: FAIL" in proc.stdout:
        return TestReport(False, output)
    raise HarnessError(f"the sandbox gave no verdict (exit {proc.returncode}): {output[-500:]}")
