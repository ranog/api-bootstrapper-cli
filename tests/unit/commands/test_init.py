from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from api_bootstrapper_cli.cli import app
from api_bootstrapper_cli.core.init_project_use_case import (
    InitializationFailure,
    InitializeProjectOutcome,
)
from api_bootstrapper_cli.core.project_metadata import (
    ProjectMetadata,
    ProjectMetadataStore,
)
from api_bootstrapper_cli.core.project_profiles import ArtifactResult, ArtifactState
from tests.conftest import strip_ansi_codes


runner = CliRunner()


def stub_initialize_project_use_case(
    monkeypatch: pytest.MonkeyPatch, target: Path
) -> None:
    outcome = InitializeProjectOutcome(
        profile_identifier="fastapi-postgres-api",
        profile_version="1.0.0",
        metadata_path=target / ".api-bootstrapper.json",
        artifacts=(),
        next_steps=("Inspect .api-bootstrapper.json.",),
    )

    class FakeInitializeProjectUseCase:
        def execute(self, _request: object) -> InitializeProjectOutcome:
            return outcome

    monkeypatch.setattr(
        "api_bootstrapper_cli.commands.init.InitializeProjectUseCase",
        FakeInitializeProjectUseCase,
    )


def test_should_show_init_help() -> None:
    result = runner.invoke(app, ["init", "--help"])
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 0
    assert "Initialize a complete Python project" in output
    assert "--python" in output
    assert "-p" in output
    assert "--path" in output


def test_should_show_profile_option_in_init_help() -> None:
    result = runner.invoke(app, ["init", "--help"])

    assert result.exit_code == 0
    assert "--profile" in strip_ansi_codes(result.stdout)


def test_should_show_list_profiles_option_in_init_help() -> None:
    result = runner.invoke(app, ["init", "--help"])

    assert result.exit_code == 0
    assert "--list-profiles" in strip_ansi_codes(result.stdout)


def test_should_show_command_in_help() -> None:
    result = runner.invoke(app, ["--help"])
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 0
    assert "init" in output


def test_should_require_python_argument() -> None:
    result = runner.invoke(app, ["init"])

    assert result.exit_code == 2
    assert "Missing option '--python'" in strip_ansi_codes(result.stderr)


@pytest.mark.parametrize(
    ("manager", "install", "use_explicit_path"),
    [
        ("pyenv", True, True),
        ("pyenv", False, False),
        ("uv", True, False),
        ("uv", False, True),
    ],
)
def test_should_accept_existing_manager_install_and_path_matrix(
    manager: str,
    install: bool,
    use_explicit_path: bool,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / "explicit-target" if use_explicit_path else tmp_path
    arguments = ["init", "--python", "3.12.12", "--manager", manager]
    arguments.append("--install" if install else "--no-install")
    stub_initialize_project_use_case(monkeypatch, target)

    if use_explicit_path:
        arguments.extend(["--path", str(target)])
    else:
        monkeypatch.chdir(target)

    result = runner.invoke(app, arguments)

    assert result.exit_code == 0
    assert "Project initialized successfully" in strip_ansi_codes(result.stdout)


@pytest.mark.parametrize(
    "profile_arguments", [[], ["--profile", "fastapi-postgres-api"]]
)
def test_should_show_selected_profile_before_success_without_confirmation(
    profile_arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    stub_initialize_project_use_case(monkeypatch, tmp_path)

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--path",
            str(tmp_path),
            *profile_arguments,
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 0
    assert "Selected profile: fastapi-postgres-api (1.0.0)" in output
    assert output.index("Selected profile:") < output.index(
        "Project initialized successfully"
    )
    assert "Metadata: .api-bootstrapper.json" in output
    assert "Confirm" not in output


def test_should_list_profiles_without_creation_inputs_or_target_mutation(
    tmp_path: Path,
) -> None:
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_text("unchanged", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "init",
            "--list-profiles",
            "--path",
            str(tmp_path),
            "--manager",
            "unknown-manager",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 0
    assert "fastapi-postgres-api" in output
    assert "1.0.0" in output
    assert "[default]" in output
    assert sentinel.read_text(encoding="utf-8") == "unchanged"


def test_should_explain_invalid_profile_with_a_validation_step_and_next_step(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--profile",
            "FastAPI-Postgres-API",
            "--path",
            str(target),
            "--no-install",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 1
    assert "FastAPI-Postgres-API" in output
    assert "Profile: FastAPI-Postgres-API" in output
    assert "Step: validation" in output
    assert "Next step: Choose an installed profile and retry the command." in output
    assert not target.exists()


def test_should_reject_an_explicitly_empty_profile_without_target_io(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--profile",
            "",
            "--path",
            str(target),
            "--no-install",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 1
    assert "Unknown profile ''" in output
    assert "fastapi-postgres-api" in output
    assert not target.exists()


def test_should_explain_partial_failure_with_profile_step_and_next_step(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class FailingInitializeProjectUseCase:
        def execute(self, _request: object) -> InitializeProjectOutcome:
            raise InitializationFailure(
                profile_identifier="fastapi-postgres-api",
                step="environment",
                completed_artifacts=(
                    ArtifactResult(Path("src/main.py"), ArtifactState.CREATED),
                ),
                retry_hint="Resolve the environment issue and retry the command.",
            )

    monkeypatch.setattr(
        "api_bootstrapper_cli.commands.init.InitializeProjectUseCase",
        FailingInitializeProjectUseCase,
    )

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--path",
            str(tmp_path),
            "--no-install",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 1
    assert "Profile: fastapi-postgres-api" in output
    assert "Step: environment" in output
    assert "Next step: Resolve the environment issue and retry the command." in output


def test_should_explain_path_conflict_with_profile_step_and_next_step(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / "src").write_text("not a directory", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--path",
            str(target),
            "--no-install",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 1
    assert "src" in output
    assert "Profile: fastapi-postgres-api" in output
    assert "Step: validation" in output
    assert "Next step: Replace the conflicting path and retry the command." in output


def test_should_explain_metadata_mismatch_with_profile_step_and_next_step(
    tmp_path: Path,
) -> None:
    ProjectMetadataStore().write(
        tmp_path,
        ProjectMetadata(
            profile_identifier="fastapi-postgres-api",
            profile_version="0.9.0",
        ),
    )

    result = runner.invoke(
        app,
        [
            "init",
            "--python",
            "3.12.12",
            "--path",
            str(tmp_path),
            "--no-install",
        ],
    )
    output = strip_ansi_codes(result.stdout)

    assert result.exit_code == 1
    assert "0.9.0" in output
    assert "Profile: fastapi-postgres-api" in output
    assert "Step: validation" in output
    assert "Next step: Use a CLI version compatible with the recorded profile" in output
    assert "automatic migration is not supported" in output
