"""Command line: `python -m agentteam run|status|approve`."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from agentteam.context.board import Board
from agentteam.llm.ollama import OllamaProvider
from agentteam.orchestrator.loop import run_loop
from agentteam.sources.yaml_source import load_ticket
from agentteam.tools.commands import PROJECT
from agentteam.tools.git import create_worktree, diff_from_main, merge_into_main

RUNS = PROJECT / ".agent-workspaces" / "runs"
DEFAULT_MODEL = "llama3.2:3b"


def latest_run(ticket_id: str) -> Path:
    boards = sorted(RUNS.glob(f"{ticket_id}/*/board.json"))
    if not boards:
        raise ValueError(f"no runs for {ticket_id}")
    return boards[-1].parent


def cmd_run(ticket_id: str, model: str) -> int:
    ticket = load_ticket(ticket_id)
    run_dir = RUNS / ticket_id / datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    work = create_worktree(PROJECT / "todocorp", run_dir, f"agent/{ticket_id}")
    board = Board.create(run_dir / "board.json", ticket_id, model)
    print(f"Run folder: {run_dir}")
    status = run_loop(board, OllamaProvider(model), ticket, work)
    print(f"Status: {status}")
    if board.data.get("reason"):
        print(board.data["reason"])
    return 0 if status == "awaiting_approval" else 1


def cmd_status(ticket_id: str | None) -> int:
    tickets = [ticket_id] if ticket_id else sorted(p.name for p in RUNS.glob("*"))
    for name in tickets:
        run_dir = latest_run(name)
        data = Board.load(run_dir / "board.json").data
        print(f"{name}  {data['status']}  model={data['model']}  {run_dir}")
        for step in data["steps"]:
            outcome = step.get("error") or step.get("verdict") or step.get("passed", "")
            print(f"  round {step['round']}  {step['step']:<9} {outcome}")
    return 0


def cmd_approve(ticket_id: str, assume_yes: bool) -> int:
    run_dir = latest_run(ticket_id)
    board = Board.load(run_dir / "board.json")
    if board.data["status"] != "awaiting_approval":
        print(f"{ticket_id} is '{board.data['status']}', not awaiting approval.")
        return 1
    print(diff_from_main(run_dir / "work"))
    if not assume_yes and input("Merge this into the run's main branch? [y/N] ").lower() != "y":
        print("Not merged.")
        return 1
    merge_into_main(run_dir, f"agent/{ticket_id}")
    board.set_status("approved")
    print(f"Merged agent/{ticket_id} into main in {run_dir / 'repo'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agentteam")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="work on one ticket")
    run.add_argument("ticket")
    run.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name")
    status = commands.add_parser("status", help="show the latest run of each ticket")
    status.add_argument("ticket", nargs="?")
    approve = commands.add_parser("approve", help="review the diff and merge it")
    approve.add_argument("ticket")
    approve.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return cmd_run(args.ticket, args.model)
        if args.command == "status":
            return cmd_status(args.ticket)
        return cmd_approve(args.ticket, args.yes)
    except (ValueError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
