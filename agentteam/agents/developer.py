"""Developer: reads the ticket and the code, replies with edits."""

from dataclasses import dataclass

from agentteam.agents.replies import BadReply, parse_object, system_prompt
from agentteam.llm.base import Completion, Provider, Schema
from agentteam.tools.workspace import Workspace

SCHEMA: Schema = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "edits": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search": {"type": "string"},
                    "replace": {"type": "string"},
                },
                "required": ["path", "search", "replace"],
            },
        },
    },
    "required": ["summary", "edits"],
}


@dataclass(frozen=True)
class Edit:
    path: str
    search: str
    replace: str


@dataclass(frozen=True)
class DeveloperReply:
    summary: str
    edits: list[Edit]
    completion: Completion


def build_prompt(ticket: str, workspace: Workspace, feedback: str) -> str:
    files = "".join(
        f"\n=== {name} ===\n{workspace.read(name)}" for name in workspace.source_files()
    )
    prompt = f"PROJECT FILES:{files}\n\nTICKET:\n{ticket}"
    if feedback:
        prompt += (
            "\nYour earlier changes are already in the files above. Fix these problems:\n"
            + feedback
        )
    return prompt


def develop(provider: Provider, ticket: str, workspace: Workspace, feedback: str) -> DeveloperReply:
    completion = provider.complete(
        system_prompt("developer"), build_prompt(ticket, workspace, feedback), SCHEMA
    )
    value = parse_object(completion)
    try:
        edits = [Edit(str(e["path"]), str(e["search"]), str(e["replace"])) for e in value["edits"]]
    except (KeyError, TypeError) as error:
        raise BadReply("reply has no usable list of edits", completion) from error
    if not edits:
        raise BadReply("reply contains no edits", completion)
    return DeveloperReply(str(value.get("summary", "")), edits, completion)
