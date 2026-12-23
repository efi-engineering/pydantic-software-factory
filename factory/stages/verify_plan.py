from __future__ import annotations

from pathlib import PurePosixPath
from typing import Protocol

import logfire

from factory.config_model import RepoConfig
from factory.stages.verify import VerifySandbox


class ChangedPathsSandbox(VerifySandbox, Protocol):
    pass


def paths_from_porcelain(output: str) -> list[str]:
    paths: list[str] = []
    for line in output.splitlines():
        if len(line) < 4:
            continue
        body = line[3:].strip()
        if not body:
            continue
        if " -> " in body:
            body = body.split(" -> ", 1)[1]
        paths.append(body)
    return list(dict.fromkeys(paths))


def path_is_doc_only(path: str, extensions: tuple[str, ...]) -> bool:
    name = PurePosixPath(path).name
    if name in {"LICENSE", "CHANGELOG", "CODE_OF_CONDUCT", "CONTRIBUTING", "AUTHORS", "README"}:
        return True
    lower = name.lower()
    return any(lower.endswith(extension) for extension in extensions)


def all_doc_only(paths: list[str], extensions: tuple[str, ...]) -> bool:
    return bool(paths) and all(path_is_doc_only(path, extensions) for path in paths)


def select_verify_commands(config: RepoConfig, changed_paths: list[str]) -> tuple[str, ...]:
    if config.verify_doc_only is None or not all_doc_only(changed_paths, config.doc_only_extensions):
        return config.verify
    return config.verify_doc_only


async def list_changed_paths(sandbox: ChangedPathsSandbox) -> list[str]:
    result = await sandbox.exec(
        "git status --porcelain --untracked-files=all",
        timeout_seconds=60,
        as_runner=True,
    )
    if result.exit_code != 0:
        raise RuntimeError(f"git status exited {result.exit_code}: {result.stderr.strip()[-300:]}")
    return paths_from_porcelain(result.stdout)


async def planned_verify_commands(sandbox: ChangedPathsSandbox, config: RepoConfig) -> tuple[str, ...]:
    changed = await list_changed_paths(sandbox)
    commands = select_verify_commands(config, changed)
    logfire.info(
        "selected verify commands",
        changed_files=changed,
        doc_only=config.verify_doc_only is not None and all_doc_only(changed, config.doc_only_extensions),
        command_count=len(commands),
    )
    return commands


def verify_instructions(repo_config: RepoConfig) -> str:
    from factory.format import verbatim_code_span

    def bullets(commands: tuple[str, ...]) -> str:
        if not commands:
            return "- (none)"
        return "\n".join(f"- {verbatim_code_span(command)}" for command in commands)

    lines = [f"## Verify commands\n\n{bullets(repo_config.verify)}"]
    if repo_config.verify_doc_only is not None:
        suffixes = ", ".join(repo_config.doc_only_extensions)
        lines.append(
            f"## Doc-only changes\n\n"
            f"If every file you change is documentation-only ({suffixes}, or names like README), "
            f"the workflow runs this lighter set instead:\n\n{bullets(repo_config.verify_doc_only)}"
        )
    return "\n\n".join(lines)
