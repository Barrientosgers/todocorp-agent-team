"""Reviewer: scores the diff against the conventions and the ticket."""

from dataclasses import dataclass
from typing import Any

from agentteam.agents.replies import BadReply, parse_object, system_prompt
from agentteam.llm.base import Completion, Provider, Schema

SCHEMA: Schema = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "minimum": 1, "maximum": 5},
        "verdict": {"type": "string", "enum": ["approve", "request_changes"]},
        "comments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "line": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["file", "line", "comment"],
            },
        },
    },
    "required": ["score", "verdict", "comments"],
}


@dataclass(frozen=True)
class Review:
    score: int
    verdict: str
    comments: list[dict[str, Any]]
    completion: Completion

    @property
    def approved(self) -> bool:
        return self.verdict == "approve" and self.score >= 4

    def feedback(self) -> str:
        lines = [f"- {c.get('file')}:{c.get('line')}: {c.get('comment')}" for c in self.comments]
        return "\n".join(lines) or "The reviewer rejected the change without comments."


def review(provider: Provider, ticket: str, conventions: str, diff: str) -> Review:
    prompt = f"CONVENTIONS:\n{conventions}\n\nTICKET:\n{ticket}\n\nDIFF:\n{diff}"
    completion = provider.complete(system_prompt("reviewer"), prompt, SCHEMA)
    value = parse_object(completion)
    score, verdict = value.get("score"), value.get("verdict")
    comments = value.get("comments")
    if not isinstance(score, int) or not 1 <= score <= 5:
        raise BadReply("score must be a whole number from 1 to 5", completion)
    if verdict not in ("approve", "request_changes") or not isinstance(comments, list):
        raise BadReply("reply needs a verdict and a list of comments", completion)
    return Review(score, verdict, [c for c in comments if isinstance(c, dict)], completion)
