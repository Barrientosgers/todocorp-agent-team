"""Ollama provider (local, free). API: https://docs.ollama.com/api/chat (read 2026-12-23).

Standard library only, so it adds no dependency.
"""

import json
import time
import urllib.error
import urllib.request

from agentteam.llm.base import Completion, ProviderError, Schema

DEFAULT_URL = "http://localhost:11434"


class OllamaProvider:
    def __init__(
        self,
        model: str,
        url: str = DEFAULT_URL,
        num_ctx: int = 16384,
        num_predict: int = 4096,
        timeout_s: int = 900,
    ) -> None:
        self.model = model
        self.url = url.rstrip("/")
        # Ollama's default on small machines is a 4k context, too small for our prompts.
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.timeout_s = timeout_s

    def complete(self, system: str, user: str, schema: Schema) -> Completion:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "format": schema,
            # Unload after each reply: on 8 GB the model and the Docker sandbox compete for memory.
            "keep_alive": 0,
            "options": {
                "num_ctx": self.num_ctx,
                "num_predict": self.num_predict,
                "temperature": 0,
                "seed": 1,
            },
        }
        request = urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                reply = json.load(response)
            text = reply["message"]["content"]
            input_tokens = int(reply.get("prompt_eval_count", 0))
            output_tokens = int(reply.get("eval_count", 0))
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
            raise ProviderError(f"Ollama call failed: {error}") from error
        # The docs do not say what happens to an over-long prompt, so never trust a full context.
        if input_tokens + output_tokens >= self.num_ctx:
            raise ProviderError(
                f"context full ({input_tokens} in + {output_tokens} out >= {self.num_ctx})"
            )
        return Completion(
            text=text,
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            seconds=time.monotonic() - started,
            stop_reason=str(reply.get("done_reason", "")),
        )
