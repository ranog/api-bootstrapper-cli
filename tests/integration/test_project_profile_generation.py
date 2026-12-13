import os
import subprocess
from pathlib import Path

import pytest

from api_bootstrapper_cli.core.init_project_use_case import (
    InitializationFailure,
    InitializeProjectRequest,
    InitializeProjectUseCase,
)
from api_bootstrapper_cli.core.project_metadata import ProjectMetadataStore
from api_bootstrapper_cli.core.project_profiles import (
    ArtifactResult,
    ArtifactState,
    ManagedPath,
    PathKind,
    ProfileCatalog,
    ProjectProfile,
    ScaffoldFailure,
    WritePolicy,
    get_installed_profile_catalog,
)
from api_bootstrapper_cli.core.protocols import ManagerChoice


def test_should_expose_the_authoritative_fastapi_postgres_api_profile() -> None:
    profile = get_installed_profile_catalog().resolve()

    assert profile.identifier == "fastapi-postgres-api"
    assert profile.version == "1.0.0"
    assert profile.purpose == "Bootstrap a FastAPI API with PostgreSQL."
    assert profile.capabilities == (
        "FastAPI application",
        "PostgreSQL service",
        "Alembic dependency",
        "Container configuration",
        "Environment example",
        "Development commands",
        "Quality hooks",
        "Automated test structure",
    )

    assert {
        managed_path.relative_path: (
            managed_path.kind,
            managed_path.policy,
            managed_path.managers,
            managed_path.owner,
        )
        for managed_path in profile.managed_paths
    } == {
        Path("."): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "initialization use case",
        ),
        Path("src"): (PathKind.DIRECTORY, WritePolicy.REUSE, None, "profile scaffold"),
        Path("src/__init__.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("src/main.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("src/database.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("src/models.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("src/schemas.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "profile scaffold",
        ),
        Path("tests/unit"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "profile scaffold",
        ),
        Path("tests/integration"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "profile scaffold",
        ),
        Path("tests/e2e"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "profile scaffold",
        ),
        Path("tests/__init__.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests/conftest.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests/unit/__init__.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests/integration/__init__.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests/integration/test_api_flow.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("tests/e2e/__init__.py"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("Makefile"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("Dockerfile"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path("docker-compose.yml"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path(".env.example"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "profile scaffold",
        ),
        Path(".gitignore"): (
            PathKind.FILE,
            WritePolicy.MERGE,
            None,
            "profile scaffold",
        ),
        Path(".python-version"): (
            PathKind.FILE,
            WritePolicy.MERGE,
            None,
            "Python environment manager",
        ),
        Path(".venv"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "dependency manager",
        ),
        Path("pyproject.toml"): (
            PathKind.FILE,
            WritePolicy.MERGE,
            None,
            "dependency manager and pre-commit manager",
        ),
        Path("poetry.lock"): (
            PathKind.FILE,
            WritePolicy.REUSE,
            frozenset({ManagerChoice.pyenv}),
            "Poetry",
        ),
        Path("uv.lock"): (
            PathKind.FILE,
            WritePolicy.REUSE,
            frozenset({ManagerChoice.uv}),
            "uv",
        ),
        Path(".vscode"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "editor writer",
        ),
        Path(".vscode/settings.json"): (
            PathKind.FILE,
            WritePolicy.MERGE,
            None,
            "editor writer",
        ),
        Path(".pre-commit-config.yaml"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "pre-commit manager",
        ),
        Path(".git/hooks"): (
            PathKind.DIRECTORY,
            WritePolicy.REUSE,
            None,
            "external pre-commit command",
        ),
        Path(".api-bootstrapper.json"): (
            PathKind.FILE,
            WritePolicy.CREATE_ONLY,
            None,
            "metadata store",
        ),
    }


def test_should_generate_the_current_scaffold_for_the_installed_profile(
    tmp_path: Path,
) -> None:
    profile = get_installed_profile_catalog().resolve()

    artifacts = profile.scaffold(tmp_path, ManagerChoice.pyenv, "3.12.12")

    assert (tmp_path / "src" / "main.py").exists()
    assert (tmp_path / "tests" / "integration" / "test_api_flow.py").exists()
    assert (tmp_path / "Dockerfile").exists()
    assert (tmp_path / "docker-compose.yml").exists()
    assert (tmp_path / ".env.example").exists()
    assert (tmp_path / "Makefile").exists()
    assert all(
        artifact.state == ArtifactState.CREATED
        for artifact in artifacts
        if artifact.relative_path != Path(".gitignore")
    )
    assert ArtifactResult(Path(".gitignore"), ArtifactState.SKIPPED) in artifacts


@pytest.mark.parametrize(
    ("manager", "expected_install_command"),
    [
        (ManagerChoice.pyenv, "poetry install --no-root"),
        (ManagerChoice.uv, "uv sync --all-groups"),
    ],
)
def test_should_generate_manager_specific_commands_and_shared_capabilities(
    manager: ManagerChoice,
    expected_install_command: str,
    tmp_path: Path,
) -> None:
    profile = get_installed_profile_catalog().resolve()

    profile.scaffold(tmp_path, manager, "3.12.12")

    assert expected_install_command in (tmp_path / "Makefile").read_text(
        encoding="utf-8"
    )
    assert "image: postgres:16-alpine" in (tmp_path / "docker-compose.yml").read_text(
        encoding="utf-8"
    )
    assert "alembic" in profile.capabilities[2].lower()
    assert not (tmp_path / "alembic.ini").exists()
    assert not (tmp_path / "alembic").exists()


@pytest.mark.integration
@pytest.mark.slow
def test_should_generate_a_runnable_uv_profile_with_migration_foundation(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "uv-project"
    outcome = InitializeProjectUseCase().execute(
        InitializeProjectRequest(
            project_root=project_root,
            python_version="3.12.12",
            manager=ManagerChoice.uv,
            install_dependencies=True,
        )
    )
    environment = os.environ.copy()
    environment.pop("VIRTUAL_ENV", None)

    generated_tests = subprocess.run(
        ["uv", "run", "pytest"],
        cwd=project_root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    alembic_help = subprocess.run(
        ["uv", "run", "alembic", "--help"],
        cwd=project_root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    compose_services = subprocess.run(
        ["docker", "compose", "config", "--services"],
        cwd=project_root,
        check=False,
        capture_output=True,
        text=True,
    )

    assert outcome.profile_identifier == "fastapi-postgres-api"
    assert ProjectMetadataStore().read(project_root) is not None
    assert generated_tests.returncode == 0, generated_tests.stderr
    assert alembic_help.returncode == 0, alembic_help.stderr
    assert compose_services.returncode == 0, compose_services.stderr
    assert compose_services.stdout.splitlines() == ["db"]
    assert not (project_root / "alembic.ini").exists()
    assert not (project_root / "alembic").exists()


@pytest.mark.parametrize("conflict_path", [Path("src"), Path("Dockerfile")])
def test_should_reject_file_system_kind_conflicts_before_scaffolding(
    conflict_path: Path, tmp_path: Path
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    conflicting_path = project_root / conflict_path
    if conflict_path == Path("src"):
        conflicting_path.write_text("not a directory", encoding="utf-8")
    else:
        conflicting_path.mkdir()

    use_case = InitializeProjectUseCase(
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
    )

    with pytest.raises(ValueError):
        use_case.execute(
            InitializeProjectRequest(
                project_root=project_root,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert sorted(path.name for path in project_root.iterdir()) == [conflict_path.name]


def test_should_reject_managed_symlink_before_scaffolding(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    linked_directory = tmp_path / "linked-directory"
    project_root.mkdir()
    linked_directory.mkdir()
    (project_root / "src").symlink_to(linked_directory, target_is_directory=True)

    use_case = InitializeProjectUseCase(
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
    )

    with pytest.raises(ValueError):
        use_case.execute(
            InitializeProjectRequest(
                project_root=project_root,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert list(linked_directory.iterdir()) == []


def test_should_preserve_user_owned_local_environment_file(tmp_path: Path) -> None:
    local_environment = tmp_path / ".env.local"
    local_environment.write_bytes(b"USER_VALUE=keep\n")

    get_installed_profile_catalog().resolve().scaffold(
        tmp_path, ManagerChoice.uv, "3.12.12"
    )

    assert local_environment.read_bytes() == b"USER_VALUE=keep\n"


def test_should_preserve_create_only_content_and_merge_gitignore_additively(
    tmp_path: Path,
) -> None:
    makefile = tmp_path / "Makefile"
    gitignore = tmp_path / ".gitignore"
    makefile.write_bytes(b"custom-target:\n\t@echo keep\n")
    gitignore.write_bytes(b"custom-entry\n")

    artifacts = (
        get_installed_profile_catalog()
        .resolve()
        .scaffold(tmp_path, ManagerChoice.uv, "3.12.12")
    )

    assert makefile.read_bytes() == b"custom-target:\n\t@echo keep\n"
    assert gitignore.read_bytes() == b"custom-entry\n\n.vscode/\n.idea/\n"
    assert ArtifactState.PRESERVED in {artifact.state for artifact in artifacts}
    assert ArtifactResult(Path(".gitignore"), ArtifactState.UPDATED) in artifacts


def test_should_classify_missing_optional_gitignore_as_skipped(tmp_path: Path) -> None:
    artifacts = (
        get_installed_profile_catalog()
        .resolve()
        .scaffold(tmp_path, ManagerChoice.uv, "3.12.12")
    )

    assert ArtifactResult(Path(".gitignore"), ArtifactState.SKIPPED) in artifacts


def test_should_recreate_only_missing_artifacts_on_idempotent_retry(
    tmp_path: Path,
) -> None:
    profile = get_installed_profile_catalog().resolve()
    profile.scaffold(tmp_path, ManagerChoice.uv, "3.12.12")
    makefile = tmp_path / "Makefile"
    local_environment = tmp_path / ".env.local"
    testing_environment = tmp_path / ".env.testing"
    gitignore = tmp_path / ".gitignore"
    dockerfile = tmp_path / "Dockerfile"
    makefile.write_bytes(b"custom-target:\n\t@echo keep\n")
    local_environment.write_bytes(b"LOCAL_VALUE=keep\n")
    testing_environment.write_bytes(b"TESTING_VALUE=keep\n")
    gitignore.write_bytes(b"custom-entry\n")
    dockerfile.unlink()

    retry_artifacts = profile.scaffold(tmp_path, ManagerChoice.uv, "3.12.12")
    repeated_retry_artifacts = profile.scaffold(tmp_path, ManagerChoice.uv, "3.12.12")

    assert makefile.read_bytes() == b"custom-target:\n\t@echo keep\n"
    assert local_environment.read_bytes() == b"LOCAL_VALUE=keep\n"
    assert testing_environment.read_bytes() == b"TESTING_VALUE=keep\n"
    assert gitignore.read_bytes() == b"custom-entry\n\n.vscode/\n.idea/\n"
    assert dockerfile.exists()
    assert ArtifactResult(Path("Dockerfile"), ArtifactState.CREATED) in retry_artifacts
    assert ArtifactResult(Path("Makefile"), ArtifactState.PRESERVED) in retry_artifacts
    assert ArtifactResult(Path(".gitignore"), ArtifactState.UPDATED) in retry_artifacts
    assert ArtifactResult(Path(".gitignore"), ArtifactState.PRESERVED) in (
        repeated_retry_artifacts
    )


def test_should_retry_partial_initialization_without_overwriting_user_content(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"

    def fail_environment(_request: object) -> None:
        raise RuntimeError("environment tool is unavailable")

    failing_use_case = InitializeProjectUseCase(
        bootstrap_environment=fail_environment,
        configure_pre_commit=lambda _root, _manager: None,
    )

    with pytest.raises(InitializationFailure, match="environment"):
        failing_use_case.execute(
            InitializeProjectRequest(
                project_root=project_root,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    makefile = project_root / "Makefile"
    makefile.write_bytes(makefile.read_bytes() + b"\n# user-owned change\n")
    expected_makefile = makefile.read_bytes()
    (project_root / "Dockerfile").unlink()

    outcome = InitializeProjectUseCase(
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
    ).execute(
        InitializeProjectRequest(
            project_root=project_root,
            python_version="3.12.12",
            manager=ManagerChoice.uv,
            install_dependencies=False,
        )
    )

    assert (project_root / ".api-bootstrapper.json").exists()
    assert outcome.metadata_path == project_root / ".api-bootstrapper.json"
    assert makefile.read_bytes() == expected_makefile
    assert (project_root / "Dockerfile").exists()


def test_should_resume_after_a_scaffold_reports_completed_artifacts(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"
    main_artifact = ArtifactResult(Path("src/main.py"), ArtifactState.CREATED)

    def failing_scaffold(
        root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        main_path = root / main_artifact.relative_path
        main_path.parent.mkdir(parents=True)
        main_path.write_text("generated", encoding="utf-8")
        raise ScaffoldFailure(
            "scaffold interrupted",
            completed_artifacts=(main_artifact,),
        )

    failed_profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
            ManagedPath(Path("Dockerfile"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=failing_scaffold,
    )
    failing_use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(failed_profile,),
            default_identifier=failed_profile.identifier,
        ),
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
    )

    with pytest.raises(InitializationFailure) as failure:
        failing_use_case.execute(
            InitializeProjectRequest(
                project_root=project_root,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert failure.value.completed_artifacts == (main_artifact,)
    assert not (project_root / ".api-bootstrapper.json").exists()

    expected_main = (project_root / "src/main.py").read_bytes()

    def retry_scaffold(
        root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        dockerfile = root / "Dockerfile"
        dockerfile.write_text("FROM python:3.12\n", encoding="utf-8")
        return (
            ArtifactResult(Path("src/main.py"), ArtifactState.PRESERVED),
            ArtifactResult(Path("Dockerfile"), ArtifactState.CREATED),
        )

    retry_profile = ProjectProfile(
        identifier=failed_profile.identifier,
        version=failed_profile.version,
        purpose=failed_profile.purpose,
        capabilities=failed_profile.capabilities,
        managed_paths=failed_profile.managed_paths,
        scaffold=retry_scaffold,
    )
    outcome = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(retry_profile,),
            default_identifier=retry_profile.identifier,
        ),
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
    ).execute(
        InitializeProjectRequest(
            project_root=project_root,
            python_version="3.12.12",
            manager=ManagerChoice.uv,
            install_dependencies=False,
        )
    )

    assert (project_root / "src/main.py").read_bytes() == expected_main
    assert (project_root / "Dockerfile").exists()
    assert outcome.metadata_path == project_root / ".api-bootstrapper.json"
