"""The one interface every model provider implements, so agents never care which model runs."""

from dataclasses import dataclass
from typing import Any, Protocol

Schema = dict[str, Any]


class ProviderError(Exception):
    """The model could not be called or gave an unusable transport-level answer."""


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    seconds: float
    stop_reason: str
    cost_usd: float = 0.0


class Provider(Protocol):
    def complete(self, system: str, user: str, schema: Schema) -> Completion:
        """Return one reply that should be JSON matching `schema`."""
        ...
