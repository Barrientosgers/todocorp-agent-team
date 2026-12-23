"""Developer -> Tester -> Reviewer, at most MAX_ROUNDS times, then escalate to the human."""

from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from agentteam.agents.developer import develop
from agentteam.agents.replies import BadReply
from agentteam.agents.reviewer import review
from agentteam.agents.tester import HarnessError, TestReport, run_checks
from agentteam.context.board import Board
from agentteam.llm.base import Completion, Provider, ProviderError
from agentteam.tools.git import commit_all, diff_from_main
from agentteam.tools.workspace import Workspace, WorkspaceError

MAX_ROUNDS = 3
Checker = Callable[[Path], TestReport]


def usage(completion: Completion) -> dict[str, object]:
    """What one model call cost, plus its raw reply."""
    return asdict(completion)


def run_loop(
    board: Board,
    provider: Provider,
    ticket: str,
    work: Path,
    checker: Checker = run_checks,
) -> str:
    """Run the loop and return the final status: awaiting_approval, escalated or error."""
    workspace = Workspace(work)
    feedback = ""
    try:
        for number in range(1, MAX_ROUNDS + 1):
            feedback = run_round(board, provider, ticket, workspace, feedback, number, checker)
            if not feedback:
                board.set_status("awaiting_approval")
                return "awaiting_approval"
    except (ProviderError, HarnessError) as error:
        board.set_status("error", str(error))
        return "error"
    board.set_status("escalated", f"not approved after {MAX_ROUNDS} rounds:\n{feedback}")
    return "escalated"


def run_round(
    board: Board,
    provider: Provider,
    ticket: str,
    workspace: Workspace,
    feedback: str,
    number: int,
    checker: Checker,
) -> str:
    """One round. Returns what the Developer must fix, or "" when the change is approved."""
    try:
        reply = develop(provider, ticket, workspace, feedback)
    except BadReply as error:
        board.log("developer", number, error=str(error), **usage(error.completion))
        return f"{feedback}\nYour last reply could not be used: {error}".strip()

    problems = []
    for edit in reply.edits:
        try:
            workspace.edit(edit.path, edit.search, edit.replace)
        except (WorkspaceError, OSError, UnicodeError) as error:
            problems.append(f"- edit not applied: {error}")
    board.log(
        "developer",
        number,
        feedback_given=feedback,
        summary=reply.summary,
        edit_problems=problems,
        **usage(reply.completion),
    )
    commit_all(workspace.root, f"Round {number}")

    report = checker(workspace.root)
    board.log("tester", number, passed=report.passed, output=report.output)
    if problems or not report.passed:
        failures = "" if report.passed else f"Checks failed:\n{report.feedback()}"
        return "\n".join([*problems, failures]).strip()

    diff = diff_from_main(workspace.root)
    if not diff:
        return "Nothing changed. Make the edits the ticket asks for."
    try:
        verdict = review(provider, ticket, workspace.read("CONVENTIONS.md"), diff)
    except BadReply as error:
        board.log("reviewer", number, error=str(error), **usage(error.completion))
        return f"The review could not be read ({error}). Check your change again."
    board.log(
        "reviewer",
        number,
        score=verdict.score,
        verdict=verdict.verdict,
        comments=verdict.comments,
        diff=diff,
        **usage(verdict.completion),
    )
    return "" if verdict.approved else f"Review comments:\n{verdict.feedback()}"
