"""Ask a model for JSON and check its shape; small models get it wrong sometimes."""

import json
from pathlib import Path
from typing import Any

from agentteam.llm.base import Completion

PROMPTS = Path(__file__).parent / "prompts"


class BadReply(Exception):
    def __init__(self, message: str, completion: Completion) -> None:
        super().__init__(message)
        self.completion = completion


def system_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text()


def parse_object(completion: Completion) -> dict[str, Any]:
    try:
        value = json.loads(completion.text)
    except ValueError as error:
        cut = " (cut off at the length limit)" if completion.stop_reason == "length" else ""
        raise BadReply(f"reply is not valid JSON{cut}", completion) from error
    if not isinstance(value, dict):
        raise BadReply("reply is not a JSON object", completion)
    return value
