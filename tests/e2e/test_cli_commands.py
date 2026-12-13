from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from api_bootstrapper_cli.cli import app
from api_bootstrapper_cli.core.bootstrap_env_use_case import BootstrapEnvironmentRequest
from api_bootstrapper_cli.core.init_project_use_case import (
    InitializeProjectOutcome,
    InitializeProjectRequest,
    InitializeProjectUseCase,
)
from api_bootstrapper_cli.core.project_metadata import (
    ProjectMetadata,
    ProjectMetadataStore,
)
from api_bootstrapper_cli.core.protocols import ManagerChoice
from api_bootstrapper_cli.core.shell import CommandResult, ShellError
from tests.conftest import strip_ansi_codes


runner = CliRunner()


def _poetry_exec_success(*args, **kwargs) -> CommandResult:
    command = args[0]
    if command == ["poetry", "--version"]:
        return CommandResult(stdout="Poetry 1.7.0", stderr="", returncode=0)
    return CommandResult(stdout="", stderr="", returncode=0)


@pytest.mark.e2e
def test_should_list_profiles_without_mutating_sentinel_target(tmp_path: Path) -> None:
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_bytes(b"preserve these bytes")

    result = runner.invoke(
        app,
        [
            "init",
            "--list-profiles",
            "--path",
            str(tmp_path),
            "--profile",
            "unknown-profile",
            "--manager",
            "unknown-manager",
            "--no-install",
        ],
    )

    assert result.exit_code == 0
    assert "fastapi-postgres-api" in strip_ansi_codes(result.stdout)
    assert sentinel.read_bytes() == b"preserve these bytes"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["sentinel.txt"]


@pytest.mark.e2e
def test_should_reject_unknown_profile_without_creating_the_target(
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

    assert result.exit_code == 1
    assert "FastAPI-Postgres-API" in strip_ansi_codes(result.stdout)
    assert not target.exists()


@pytest.mark.e2e
def test_should_reject_profile_version_mismatch_without_mutating_the_target(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    sentinel = target / "sentinel.txt"
    sentinel.write_bytes(b"preserve these bytes")
    ProjectMetadataStore().write(
        target,
        ProjectMetadata(
            profile_identifier="fastapi-postgres-api",
            profile_version="0.9.0",
        ),
    )
    expected_files = {
        path.name: path.read_bytes() for path in target.iterdir() if path.is_file()
    }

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

    assert result.exit_code == 1
    assert "0.9.0" in strip_ansi_codes(result.stdout)
    assert {
        path.name: path.read_bytes() for path in target.iterdir() if path.is_file()
    } == expected_files


@pytest.mark.e2e
def test_should_retry_partial_initialization_without_overwriting_user_content(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fail_environment = True

    def bootstrap_environment(_request: object) -> None:
        nonlocal fail_environment
        if fail_environment:
            fail_environment = False
            raise RuntimeError("environment tool is unavailable")

    class ControlledInitializeProjectUseCase:
        def __init__(self) -> None:
            self._use_case = InitializeProjectUseCase(
                bootstrap_environment=bootstrap_environment,
                configure_pre_commit=lambda _root, _manager: None,
            )

        def execute(
            self, request: InitializeProjectRequest
        ) -> InitializeProjectOutcome:
            return self._use_case.execute(request)

    monkeypatch.setattr(
        "api_bootstrapper_cli.commands.init.InitializeProjectUseCase",
        ControlledInitializeProjectUseCase,
    )
    target = tmp_path / "target"
    arguments = [
        "init",
        "--python",
        "3.12.12",
        "--manager",
        "uv",
        "--path",
        str(target),
        "--no-install",
    ]

    failed_result = runner.invoke(app, arguments)
    assert failed_result.exit_code == 1
    assert "Step: environment" in strip_ansi_codes(failed_result.stdout)
    assert not (target / ".api-bootstrapper.json").exists()
    makefile = target / "Makefile"
    makefile.write_bytes(makefile.read_bytes() + b"\n# user-owned change\n")
    expected_makefile = makefile.read_bytes()
    (target / "Dockerfile").unlink()

    retry_result = runner.invoke(app, arguments)

    assert retry_result.exit_code == 0
    assert makefile.read_bytes() == expected_makefile
    assert (target / "Dockerfile").exists()


@pytest.mark.e2e
@pytest.mark.parametrize("manager", [ManagerChoice.pyenv, ManagerChoice.uv])
@pytest.mark.parametrize("install_dependencies", [True, False])
@pytest.mark.parametrize("use_explicit_path", [True, False])
@pytest.mark.parametrize("use_explicit_profile", [True, False])
def test_should_support_the_complete_profile_compatibility_matrix(
    manager: ManagerChoice,
    install_dependencies: bool,
    use_explicit_path: bool,
    use_explicit_profile: bool,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    bootstrap_requests: list[BootstrapEnvironmentRequest] = []
    pre_commit_requests: list[tuple[Path, ManagerChoice]] = []

    def bootstrap_environment(request: BootstrapEnvironmentRequest) -> None:
        bootstrap_requests.append(request)

    def configure_pre_commit(root: Path, selected_manager: ManagerChoice) -> None:
        pre_commit_requests.append((root, selected_manager))

    class ControlledInitializeProjectUseCase:
        def __init__(self) -> None:
            self.delegate = InitializeProjectUseCase(
                bootstrap_environment=bootstrap_environment,
                configure_pre_commit=configure_pre_commit,
            )

        def execute(
            self, request: InitializeProjectRequest
        ) -> InitializeProjectOutcome:
            return self.delegate.execute(request)

    monkeypatch.setattr(
        "api_bootstrapper_cli.commands.init.InitializeProjectUseCase",
        ControlledInitializeProjectUseCase,
    )
    project_root = tmp_path / "project"
    arguments = [
        "init",
        "--python",
        "3.12.12",
        "--manager",
        manager.value,
        "--install" if install_dependencies else "--no-install",
    ]
    if use_explicit_path:
        arguments.extend(["--path", str(project_root)])
    else:
        project_root.mkdir()
        monkeypatch.chdir(project_root)
    if use_explicit_profile:
        arguments.extend(["--profile", "fastapi-postgres-api"])

    result = runner.invoke(app, arguments)

    assert result.exit_code == 0
    assert bootstrap_requests == [
        BootstrapEnvironmentRequest(
            project_root=project_root,
            python_version="3.12.12",
            install_dependencies=install_dependencies,
            manager=manager,
        )
    ]
    assert pre_commit_requests == [(project_root, manager)]
    assert ProjectMetadataStore().read(project_root) == ProjectMetadata(
        profile_identifier="fastapi-postgres-api",
        profile_version="1.0.0",
    )
    makefile = (project_root / "Makefile").read_text(encoding="utf-8")
    expected_install_command = (
        "uv sync --all-groups"
        if manager == ManagerChoice.uv
        else "poetry install --no-root"
    )
    assert expected_install_command in makefile
    assert "image: postgres:16-alpine" in (
        project_root / "docker-compose.yml"
    ).read_text(encoding="utf-8")
    assert not (project_root / "alembic.ini").exists()
    assert not (project_root / "alembic").exists()


@pytest.mark.e2e
def test_should_show_error_when_pyenv_not_installed(mocker, tmp_path: Path):
    mock_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_exec.side_effect = ShellError("pyenv not found")

    result = runner.invoke(
        app,
        [
            "bootstrap-env",
            "--path",
            str(tmp_path),
            "--python",
            "3.12.3",
            "--no-install",
        ],
    )

    assert result.exit_code != 0
    output = result.stdout + (result.stderr if hasattr(result, "stderr") else "")
    assert "pyenv" in output.lower() or result.exception is not None


@pytest.mark.e2e
def test_should_execute_full_bootstrap_workflow(
    mocker, tmp_path: Path, mock_pyproject_toml: Path
):
    project_path = mock_pyproject_toml.parent
    # Create a .venv file to simulate that it has already been created.
    (project_path / ".venv").mkdir()

    mock_pyenv_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_pyenv_exec.side_effect = [
        CommandResult(stdout="pyenv 2.3.0", stderr="", returncode=0),
        CommandResult(stdout="3.12.3\n", stderr="", returncode=0),
        CommandResult(stdout="", stderr="", returncode=0),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(stdout="", stderr="", returncode=0),
    ]

    mocker.patch(
        "api_bootstrapper_cli.core.poetry_manager.exec_cmd",
        side_effect=_poetry_exec_success,
    )

    result = runner.invoke(
        app,
        ["bootstrap-env", "--path", str(project_path), "--python", "3.12.3"],
    )

    assert result.exit_code == 0
    assert "Python" in result.stdout
    assert "Poetry" in result.stdout
    assert "VSCode" in result.stdout
    vscode_settings = project_path / ".vscode" / "settings.json"
    assert vscode_settings.exists()


@pytest.mark.e2e
def test_should_skip_install_when_flag_is_set(
    mocker, tmp_path: Path, mock_pyproject_toml: Path
):
    project_path = mock_pyproject_toml.parent
    # Create a .venv file to simulate that it has already been created.
    (project_path / ".venv").mkdir()

    mock_pyenv_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_pyenv_exec.side_effect = [
        CommandResult(stdout="pyenv 2.3.0", stderr="", returncode=0),  # is_installed
        CommandResult(
            stdout="3.12.3\n", stderr="", returncode=0
        ),  # _get_installed_versions
        CommandResult(stdout="", stderr="", returncode=0),  # set_local
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),  # get_python_path (pyenv prefix)
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),  # get_python_path (in install_pip_packages)
        CommandResult(
            stdout="", stderr="", returncode=0
        ),  # install_pip_packages (pip install)
    ]

    mock_poetry_exec = mocker.patch("api_bootstrapper_cli.core.poetry_manager.exec_cmd")
    mock_poetry_exec.side_effect = _poetry_exec_success

    result = runner.invoke(
        app,
        [
            "bootstrap-env",
            "--path",
            str(project_path),
            "--python",
            "3.12.3",
            "--no-install",
        ],
    )

    assert result.exit_code == 0
    install_calls = [
        call
        for call in mock_poetry_exec.call_args_list
        if call[0][0] == ["poetry", "install", "--no-root"]
    ]
    assert len(install_calls) == 0


@pytest.mark.e2e
def test_should_create_minimal_pyproject_when_missing(mocker, tmp_path: Path):
    pyproject_file = tmp_path / "pyproject.toml"
    assert not pyproject_file.exists()

    mock_pyenv_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_pyenv_exec.side_effect = [
        CommandResult(stdout="pyenv 2.3.0", stderr="", returncode=0),  # is_installed
        CommandResult(stdout="3.12.12\n", stderr="", returncode=0),  # versions
        CommandResult(stdout="", stderr="", returncode=0),  # set_local
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.12\n",
            stderr="",
            returncode=0,
        ),  # get_python_path (pyenv prefix)
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.12\n",
            stderr="",
            returncode=0,
        ),  # get_python_path (in install_pip_packages)
        CommandResult(
            stdout="", stderr="", returncode=0
        ),  # install_pip_packages (pip install)
    ]

    mock_poetry_exec = mocker.patch("api_bootstrapper_cli.core.poetry_manager.exec_cmd")
    mock_poetry_exec.return_value = CommandResult(stdout="", stderr="", returncode=0)

    result = runner.invoke(app, ["bootstrap-env", "--path", str(tmp_path)])

    assert result.exit_code == 0

    assert pyproject_file.exists()
    assert "Creating minimal pyproject.toml" in result.stdout
    assert "Created" in result.stdout

    assert mock_poetry_exec.call_count > 0

    vscode_settings = tmp_path / ".vscode" / "settings.json"
    assert vscode_settings.exists()


@pytest.mark.e2e
def test_should_show_poetry_command_for_normal_path(mocker, tmp_path: Path):
    project_path = tmp_path / "test_project"
    project_path.mkdir()
    (project_path / ".venv").mkdir()
    (project_path / "pyproject.toml").write_text(
        '[tool.poetry]\nname = "test"\nversion = "1.0.0"'
    )

    mock_pyenv_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_pyenv_exec.side_effect = [
        CommandResult(stdout="pyenv 2.3.0", stderr="", returncode=0),
        CommandResult(stdout="3.12.3\n", stderr="", returncode=0),
        CommandResult(stdout="", stderr="", returncode=0),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(stdout="", stderr="", returncode=0),
    ]

    mocker.patch(
        "api_bootstrapper_cli.core.poetry_manager.exec_cmd",
        side_effect=_poetry_exec_success,
    )

    result = runner.invoke(
        app,
        ["bootstrap-env", "--path", str(project_path), "--python", "3.12.3"],
    )

    assert result.exit_code == 0

    output = strip_ansi_codes(result.stdout)
    output_normalized = " ".join(output.split())

    assert "source" in output_normalized
    assert "bin/activate" in output_normalized
    assert "source $(poetry env info --path)/bin/activate" in output_normalized
    assert "# Or use:" in output_normalized


@pytest.mark.e2e
def test_should_prioritize_poetry_command_for_special_chars_path(
    mocker, tmp_path: Path
):
    project_path = tmp_path / "Área de trabalho" / "my project"
    project_path.mkdir(parents=True)
    (project_path / ".venv").mkdir()
    (project_path / "pyproject.toml").write_text(
        '[tool.poetry]\nname = "test"\nversion = "1.0.0"'
    )

    mock_pyenv_exec = mocker.patch("api_bootstrapper_cli.core.pyenv_manager.exec_cmd")
    mock_pyenv_exec.side_effect = [
        CommandResult(stdout="pyenv 2.3.0", stderr="", returncode=0),
        CommandResult(stdout="3.12.3\n", stderr="", returncode=0),
        CommandResult(stdout="", stderr="", returncode=0),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(
            stdout="/home/user/.pyenv/versions/3.12.3\n", stderr="", returncode=0
        ),
        CommandResult(stdout="", stderr="", returncode=0),
    ]

    mocker.patch(
        "api_bootstrapper_cli.core.poetry_manager.exec_cmd",
        side_effect=_poetry_exec_success,
    )

    result = runner.invoke(
        app,
        ["bootstrap-env", "--path", str(project_path), "--python", "3.12.3"],
    )

    assert result.exit_code == 0

    output_lines = result.stdout.split("\n")
    activate_section_start = None

    for i, line in enumerate(output_lines):
        if "To activate" in line:
            activate_section_start = i
            break

    assert activate_section_start is not None, "Activation message not found"
    assert (
        "source $(poetry env info --path)/bin/activate"
        in output_lines[activate_section_start + 1]
    )
    assert "if path has spaces/accents" in result.stdout
