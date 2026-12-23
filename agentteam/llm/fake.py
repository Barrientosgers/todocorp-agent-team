"""A scripted provider for tests: no network, no model."""

from agentteam.llm.base import Completion, ProviderError, Schema


class FakeProvider:
    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.prompts: list[tuple[str, str]] = []

    def complete(self, system: str, user: str, schema: Schema) -> Completion:
        self.prompts.append((system, user))
        if not self.replies:
            raise ProviderError("the fake provider has no more replies")
        return Completion(self.replies.pop(0), "fake", 0, 0, 0.0, "stop")
