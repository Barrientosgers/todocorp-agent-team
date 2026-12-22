"""Skeleton smoke test: proves the package imports and the test tooling runs."""

import agentteam


def test_agentteam_has_version() -> None:
    assert agentteam.__version__ == "0.0.1"
