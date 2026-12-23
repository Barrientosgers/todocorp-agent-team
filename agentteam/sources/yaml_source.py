"""Tickets from the local `tickets/` folder."""

import re
from pathlib import Path

from agentteam.tools.commands import PROJECT

TICKET_ID = re.compile(r"^[A-Z]+-\d+$")


def load_ticket(ticket_id: str, folder: Path = PROJECT / "tickets") -> str:
    """Return the ticket text exactly as agents see it."""
    if not TICKET_ID.match(ticket_id):
        raise ValueError(f"not a ticket id: {ticket_id}")
    path = folder / f"{ticket_id}.yaml"
    if not path.is_file():
        raise ValueError(f"no such ticket: {ticket_id}")
    return path.read_text()
