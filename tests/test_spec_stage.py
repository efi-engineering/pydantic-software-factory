from __future__ import annotations

import pytest

from factory.sandbox import ExecResult
from factory.schemas import AcceptanceCriterion, Spec, SpecDraft, SpecNotes, SpecValidation
from factory.stages import spec as spec_stage
from factory.stages.spec import draft_spec


class ListingSandbox:
    id = "sbx-test"

    def __init__(self, listing: bytes) -> None:
        self.listing = listing
        self.commands: list[str] = []

    async def exec(self, command: str, *, timeout_seconds: float | None = None, as_runner: bool = False) -> ExecResult:
        self.commands.append(command)
        if "git ls-files" in command:
            return ExecResult(0, "", "")
        return ExecResult(0, "", "")

    async def download(self, path: str) -> bytes:
        assert path.endswith("factory-git-ls-files.z")
        return self.listing

    async def upload(self, path: str, data: bytes) -> None:
        raise AssertionError("unexpected upload")

    async def close(self) -> None:
        return None


@pytest.mark.asyncio
async def test_draft_spec_lists_files_via_download_not_exec_stdout(monkeypatch: pytest.MonkeyPatch) -> None:
    sandbox = ListingSandbox(b"api/src/a.ts\x00README.md\x00")

    async def writer(_message: str, _sandbox: object) -> SpecDraft:
        return SpecDraft(
            spec=Spec(
                title="t",
                summary="s",
                problem="p",
                goals=["g"],
                non_goals=[],
                acceptance_criteria=[AcceptanceCriterion(id="AC-1", text="ok", verification="manual")],
                approach="a",
                affected_areas=[],
                test_plan="t",
                risks=[],
                assumptions=[],
                open_questions=[],
            ),
            notes=SpecNotes(findings="f", relevant_paths=[]),
        )

    def fake_validate(*_args: object, **_kwargs: object) -> SpecValidation:
        return SpecValidation()

    monkeypatch.setattr(spec_stage, "validate_spec", fake_validate)

    await draft_spec(writer, sandbox, "msg")
    assert any("git ls-files -z >" in command for command in sandbox.commands)
    assert not any(command.strip() == "git ls-files -z" for command in sandbox.commands)
