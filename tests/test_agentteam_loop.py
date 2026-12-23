"""Retry limit, escalation and the providers, with fake replies and a fake checker."""

import io
import json
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from agentteam.agents.tester import HarnessError, TestReport
from agentteam.context.board import Board
from agentteam.llm.base import ProviderError
from agentteam.llm.fake import FakeProvider
from agentteam.llm.ollama import OllamaProvider
from agentteam.orchestrator.loop import MAX_ROUNDS, run_loop
from agentteam.tools.git import create_worktree


def edit_reply(search: str = "x = 1", replace: str = "x = 2") -> str:
    edit = {"path": "app/x.py", "search": search, "replace": replace}
    return json.dumps({"summary": "s", "edits": [edit]})


def review_reply(score: int, verdict: str) -> str:
    return json.dumps({"score": score, "verdict": verdict, "comments": []})


def passing(_: Path) -> TestReport:
    return TestReport(True, "SANDBOX CHECK: PASS")


def failing(_: Path) -> TestReport:
    return TestReport(False, "boom\nSANDBOX CHECK: FAIL")


@pytest.fixture
def work(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    (source / "app").mkdir(parents=True)
    (source / "app" / "x.py").write_text("x = 1\n")
    (source / "CONVENTIONS.md").write_text("Be neat.\n")
    (tmp_path / "run").mkdir()
    return create_worktree(source, tmp_path / "run", "agent/T-1")


@pytest.fixture
def board(tmp_path: Path) -> Board:
    return Board.create(tmp_path / "board.json", "T-1", "fake")


def test_approved_change_waits_for_the_human(board: Board, work: Path) -> None:
    provider = FakeProvider([edit_reply(), review_reply(5, "approve")])
    assert run_loop(board, provider, "ticket", work, passing) == "awaiting_approval"
    assert [s["step"] for s in board.data["steps"]] == ["developer", "tester", "reviewer"]


def test_failures_go_back_to_the_developer_then_escalate(board: Board, work: Path) -> None:
    provider = FakeProvider([edit_reply(), edit_reply("x = 2", "x = 3"), "not json"])
    assert run_loop(board, provider, "ticket", work, failing) == "escalated"
    assert len(provider.prompts) == MAX_ROUNDS
    assert "boom" in provider.prompts[1][1]


def test_low_score_is_not_approval(board: Board, work: Path) -> None:
    replies = [edit_reply(), review_reply(3, "approve")]
    replies += [edit_reply("x = 2", "x = 3"), review_reply(5, "approve")]
    provider = FakeProvider(replies)
    assert run_loop(board, provider, "ticket", work, passing) == "awaiting_approval"
    assert "Review comments" in provider.prompts[2][1]


def test_unapplied_edit_is_never_approved(board: Board, work: Path) -> None:
    provider = FakeProvider([edit_reply("nope")] * MAX_ROUNDS)
    assert run_loop(board, provider, "ticket", work, passing) == "escalated"


def test_harness_failure_stops_at_once(board: Board, work: Path) -> None:
    def broken(_: Path) -> TestReport:
        raise HarnessError("docker is down")

    provider = FakeProvider([edit_reply(), edit_reply()])
    assert run_loop(board, provider, "ticket", work, broken) == "error"
    assert len(provider.prompts) == 1


def fake_ollama(monkeypatch: pytest.MonkeyPatch, reply: dict[str, Any]) -> list[dict[str, Any]]:
    sent: list[dict[str, Any]] = []

    def urlopen(request: urllib.request.Request, timeout: float) -> io.BytesIO:
        assert isinstance(request.data, bytes)
        sent.append(json.loads(request.data))
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return sent


def test_ollama_sets_the_context_and_reads_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake_ollama(
        monkeypatch, {"message": {"content": "{}"}, "prompt_eval_count": 10, "eval_count": 2}
    )
    completion = OllamaProvider("m", num_ctx=100).complete("s", "u", {"type": "object"})
    assert (completion.input_tokens, completion.output_tokens) == (10, 2)
    assert sent[0]["options"]["num_ctx"] == 100
    assert sent[0]["keep_alive"] == 0
    assert sent[0]["format"] == {"type": "object"}


def test_ollama_refuses_a_full_context(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_ollama(monkeypatch, {"message": {"content": "{}"}, "prompt_eval_count": 100})
    with pytest.raises(ProviderError):
        OllamaProvider("m", num_ctx=100).complete("s", "u", {})
