from __future__ import annotations

import pytest

from factory.config_model import RepoConfig
from factory.sandbox import ExecResult
from factory.stages.verify_plan import (
    all_doc_only,
    list_changed_paths,
    paths_from_porcelain,
    select_verify_commands,
)


def test_paths_from_porcelain_parses_modified_and_untracked() -> None:
    output = " M docs/guide.md\n?? README.md\nRM old.md -> new.md\n"
    assert paths_from_porcelain(output) == ["docs/guide.md", "README.md", "new.md"]


def test_doc_only_detection() -> None:
    assert all_doc_only(["README.md", "docs/a.md"], (".md",))
    assert not all_doc_only(["README.md", "api/src/a.ts"], (".md",))


def test_select_verify_commands_uses_doc_profile_when_configured() -> None:
    config = RepoConfig(
        base_branch="main",
        verify=("full",),
        verify_doc_only=(),
    )
    assert select_verify_commands(config, ["README.md"]) == ()
    assert select_verify_commands(config, ["api/main.ts"]) == ("full",)


def test_select_verify_commands_keeps_full_verify_when_doc_profile_unset() -> None:
    config = RepoConfig(base_branch="main", verify=("full",))
    assert select_verify_commands(config, ["README.md"]) == ("full",)


class StatusSandbox:
    def __init__(self, porcelain: str) -> None:
        self.porcelain = porcelain

    async def exec(self, command: str, *, timeout_seconds: float | None = None, as_runner: bool = False) -> ExecResult:
        assert "git status" in command
        return ExecResult(0, self.porcelain, "")


@pytest.mark.asyncio
async def test_list_changed_paths_reads_porcelain() -> None:
    sandbox = StatusSandbox("?? docs/only.md\n")
    assert await list_changed_paths(sandbox) == ["docs/only.md"]
