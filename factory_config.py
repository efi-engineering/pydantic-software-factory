from decimal import Decimal

from factory.config_model import (
    FactoryConfig,
    Labels,
    Limits,
    RepoConfig,
    SandboxSettings,
    SpendSettings,
    TelemetrySettings,
)

# Repo install/verify run as the sandbox runner; nvm is installed under RUNNER_HOME.
_NVM_DIR = 'export NVM_DIR="/opt/factory/scratch/home/.nvm"'
_NVM_USE = f'{_NVM_DIR} && . "$NVM_DIR/nvm.sh"'
_REPO = "/opt/factory/repo"

CONFIG = FactoryConfig(
    repos={
        "efi-engineering/efi-erp": RepoConfig(
            base_branch="main",
            install=(
                f'{_NVM_DIR} && ( . "$NVM_DIR/nvm.sh" 2>/dev/null || '
                f"(curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.2/install.sh | bash) ) && "
                f'. "$NVM_DIR/nvm.sh" && cd {_REPO}/api && nvm install && npm ci && '
                f"cd {_REPO}/app && nvm install && npm ci"
            ),
            verify=(
                f'bash -lc "{_NVM_USE} && cd {_REPO}/api && npm test -- --testPathPatterns=agent-setup-check"',
                f'bash -lc "{_NVM_USE} && cd {_REPO}/app && npm run build"',
            ),
            verify_doc_only=(),
            egress=(
                "registry.npmjs.org",
                "nodejs.org",
                "raw.githubusercontent.com",
                "binaries.prisma.sh",
            ),
        ),
    },
    labels=Labels(
        triage="factory:triage",
        spec_approved="factory:spec-approved",
        pr_review="factory:pr-review",
        autopilot="factory:autopilot",
    ),
    command_prefix="/factory",
    minimum_permission="write",
    limits=Limits(
        repair_rounds=2,
        max_changed_files=200,
        max_file_bytes=1_000_000,
    ),
    sandbox=SandboxSettings(timeout_seconds=4 * 60 * 60),
    spend=SpendSettings(agent_run_usd=Decimal(20), repo_day_usd=Decimal(100), day_usd=Decimal(250)),
    telemetry=TelemetrySettings(include_content=False),
)
