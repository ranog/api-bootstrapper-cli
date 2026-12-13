from pathlib import Path

import pytest

from api_bootstrapper_cli.core.bootstrap_env_use_case import BootstrapEnvironmentRequest
from api_bootstrapper_cli.core.init_project_use_case import (
    InitializationFailure,
    InitializeProjectRequest,
    InitializeProjectUseCase,
)
from api_bootstrapper_cli.core.project_metadata import (
    ProjectMetadata,
    ProjectMetadataStore,
)
from api_bootstrapper_cli.core.project_profiles import (
    ArtifactResult,
    ArtifactState,
    ManagedPath,
    PathKind,
    ProfileCatalog,
    ProjectProfile,
    ScaffoldFailure,
    WritePolicy,
)
from api_bootstrapper_cli.core.protocols import ManagerChoice


class RecordingMetadataStore(ProjectMetadataStore):
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def write(self, project_root: Path, metadata: ProjectMetadata) -> Path:
        self.events.append("metadata")
        return super().write(project_root, metadata)


@pytest.mark.parametrize("profile_identifier", [None, "fastapi-postgres-api"])
def test_should_initialize_the_default_or_explicit_profile_in_dependency_order(
    profile_identifier: str | None, tmp_path: Path
) -> None:
    events: list[str] = []
    bootstrap_requests: list[BootstrapEnvironmentRequest] = []
    pre_commit_requests: list[tuple[Path, ManagerChoice]] = []

    def scaffold(
        project_root: Path, manager: ManagerChoice, python_version: str
    ) -> tuple[ArtifactResult, ...]:
        events.append("scaffold")
        assert project_root == tmp_path
        assert manager == ManagerChoice.uv
        assert python_version == "3.13.9"
        return (ArtifactResult(Path("src/main.py"), ArtifactState.CREATED),)

    def bootstrap_environment(request: BootstrapEnvironmentRequest) -> None:
        events.append("environment")
        bootstrap_requests.append(request)

    def configure_pre_commit(project_root: Path, manager: ManagerChoice) -> None:
        events.append("pre-commit")
        pre_commit_requests.append((project_root, manager))

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=bootstrap_environment,
        configure_pre_commit=configure_pre_commit,
        metadata_store=RecordingMetadataStore(events),
    )
    request = InitializeProjectRequest(
        project_root=tmp_path,
        python_version="3.13.9",
        manager=ManagerChoice.uv,
        install_dependencies=False,
        profile_identifier=profile_identifier,
    )

    outcome = use_case.execute(request)

    assert events == ["scaffold", "environment", "pre-commit", "metadata"]
    assert bootstrap_requests == [
        BootstrapEnvironmentRequest(
            project_root=tmp_path,
            python_version="3.13.9",
            install_dependencies=False,
            manager=ManagerChoice.uv,
        )
    ]
    assert pre_commit_requests == [(tmp_path, ManagerChoice.uv)]
    assert outcome.profile_identifier == "fastapi-postgres-api"
    assert outcome.profile_version == "1.0.0"
    assert outcome.artifacts == (
        ArtifactResult(Path("src/main.py"), ArtifactState.CREATED),
    )
    assert outcome.metadata_path == tmp_path / ".api-bootstrapper.json"


@pytest.mark.parametrize(
    "profile_identifier",
    ["", "unknown-profile", "FastAPI-Postgres-API", " fastapi-postgres-api"],
)
def test_should_reject_unknown_profile_before_executing_collaborators(
    profile_identifier: str, tmp_path: Path
) -> None:
    executed_steps: list[str] = []

    def scaffold(
        _project_root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        executed_steps.append("scaffold")
        return ()

    def bootstrap_environment(_request: BootstrapEnvironmentRequest) -> None:
        executed_steps.append("environment")

    def configure_pre_commit(_project_root: Path, _manager: ManagerChoice) -> None:
        executed_steps.append("pre-commit")

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=bootstrap_environment,
        configure_pre_commit=configure_pre_commit,
    )

    with pytest.raises(ValueError, match="fastapi-postgres-api") as error:
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path / "target",
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
                profile_identifier=profile_identifier,
            )
        )

    assert f"'{profile_identifier}'" in str(error.value)
    assert executed_steps == []
    assert not (tmp_path / "target").exists()


def test_should_reject_recorded_profile_version_mismatch_before_collaborators(
    tmp_path: Path,
) -> None:
    events: list[str] = []
    ProjectMetadataStore().write(
        tmp_path,
        ProjectMetadata(
            profile_identifier="fastapi-postgres-api", profile_version="0.9.0"
        ),
    )

    def scaffold(*_args: object) -> tuple[ArtifactResult, ...]:
        events.append("scaffold")
        return ()

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=lambda _request: events.append("environment"),
        configure_pre_commit=lambda _root, _manager: events.append("pre-commit"),
    )

    with pytest.raises(ValueError, match="0.9.0"):
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert events == []


@pytest.mark.parametrize(
    "metadata_content",
    [
        "{invalid",
        '{"schema_version": 2, "profile": {"identifier": "fastapi-postgres-api", "version": "1.0.0"}}',
    ],
)
def test_should_reject_invalid_metadata_before_collaborators(
    metadata_content: str, tmp_path: Path
) -> None:
    events: list[str] = []
    (tmp_path / ".api-bootstrapper.json").write_text(metadata_content, encoding="utf-8")
    use_case = InitializeProjectUseCase(
        bootstrap_environment=lambda _request: events.append("environment"),
        configure_pre_commit=lambda _root, _manager: events.append("pre-commit"),
    )

    with pytest.raises(ValueError, match="metadata"):
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path,
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert events == []


def test_should_report_completed_artifacts_when_environment_setup_fails(
    tmp_path: Path,
) -> None:
    generated_artifact = ArtifactResult(Path("src/main.py"), ArtifactState.CREATED)

    def scaffold(
        project_root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        generated_path = project_root / generated_artifact.relative_path
        generated_path.parent.mkdir(parents=True)
        generated_path.write_text("generated", encoding="utf-8")
        return (generated_artifact,)

    def bootstrap_environment(_request: BootstrapEnvironmentRequest) -> None:
        raise RuntimeError("environment tool is unavailable")

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=bootstrap_environment,
        configure_pre_commit=lambda _root, _manager: pytest.fail(
            "Pre-commit must not run after an environment failure."
        ),
    )

    with pytest.raises(InitializationFailure) as error:
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path / "project",
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert error.value.profile_identifier == "fastapi-postgres-api"
    assert error.value.step == "environment"
    assert error.value.completed_artifacts == (generated_artifact,)
    assert "retry" in error.value.retry_hint.lower()
    assert error.value.__cause__ is not None
    assert not (tmp_path / "project" / ".api-bootstrapper.json").exists()


def test_should_report_completed_artifacts_when_pre_commit_setup_fails(
    tmp_path: Path,
) -> None:
    generated_artifact = ArtifactResult(Path("src/main.py"), ArtifactState.CREATED)

    def scaffold(
        project_root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        generated_path = project_root / generated_artifact.relative_path
        generated_path.parent.mkdir(parents=True)
        generated_path.write_text("generated", encoding="utf-8")
        return (generated_artifact,)

    def configure_pre_commit(_project_root: Path, _manager: ManagerChoice) -> None:
        raise RuntimeError("pre-commit tool is unavailable")

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=configure_pre_commit,
    )

    with pytest.raises(InitializationFailure) as error:
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path / "project",
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert error.value.profile_identifier == "fastapi-postgres-api"
    assert error.value.step == "pre-commit"
    assert error.value.completed_artifacts == (generated_artifact,)
    assert "retry" in error.value.retry_hint.lower()
    assert error.value.__cause__ is not None
    assert not (tmp_path / "project" / ".api-bootstrapper.json").exists()


def test_should_report_completed_artifacts_when_metadata_write_fails(
    tmp_path: Path,
) -> None:
    generated_artifact = ArtifactResult(Path("src/main.py"), ArtifactState.CREATED)

    class FailingMetadataStore(ProjectMetadataStore):
        def write(self, _project_root: Path, _metadata: ProjectMetadata) -> Path:
            raise OSError("metadata storage is unavailable")

    def scaffold(
        project_root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        generated_path = project_root / generated_artifact.relative_path
        generated_path.parent.mkdir(parents=True)
        generated_path.write_text("generated", encoding="utf-8")
        return (generated_artifact,)

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=lambda _request: None,
        configure_pre_commit=lambda _root, _manager: None,
        metadata_store=FailingMetadataStore(),
    )

    with pytest.raises(InitializationFailure) as error:
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path / "project",
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert error.value.profile_identifier == "fastapi-postgres-api"
    assert error.value.step == "metadata"
    assert error.value.completed_artifacts == (generated_artifact,)
    assert "retry" in error.value.retry_hint.lower()
    assert error.value.__cause__ is not None
    assert not (tmp_path / "project" / ".api-bootstrapper.json").exists()


def test_should_report_scaffold_failure_without_writing_metadata(
    tmp_path: Path,
) -> None:
    completed_artifact = ArtifactResult(Path("src/main.py"), ArtifactState.CREATED)

    def scaffold(
        project_root: Path, _manager: ManagerChoice, _python_version: str
    ) -> tuple[ArtifactResult, ...]:
        completed_path = project_root / completed_artifact.relative_path
        completed_path.parent.mkdir(parents=True)
        completed_path.write_text("generated", encoding="utf-8")
        raise ScaffoldFailure(
            "scaffold writer is unavailable",
            completed_artifacts=(completed_artifact,),
        )

    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=("FastAPI application",),
        managed_paths=(
            ManagedPath(Path("src/main.py"), PathKind.FILE, WritePolicy.CREATE_ONLY),
        ),
        scaffold=scaffold,
    )
    use_case = InitializeProjectUseCase(
        catalog=ProfileCatalog(
            profiles=(profile,), default_identifier=profile.identifier
        ),
        bootstrap_environment=lambda _request: pytest.fail(
            "Environment setup must not run after a scaffold failure."
        ),
        configure_pre_commit=lambda _root, _manager: pytest.fail(
            "Pre-commit must not run after a scaffold failure."
        ),
    )

    with pytest.raises(InitializationFailure) as error:
        use_case.execute(
            InitializeProjectRequest(
                project_root=tmp_path / "project",
                python_version="3.12.12",
                manager=ManagerChoice.uv,
                install_dependencies=False,
            )
        )

    assert error.value.profile_identifier == "fastapi-postgres-api"
    assert error.value.step == "scaffold"
    assert error.value.completed_artifacts == (completed_artifact,)
    assert "retry" in error.value.retry_hint.lower()
    assert error.value.__cause__ is not None
    assert (tmp_path / "project" / completed_artifact.relative_path).read_text(
        encoding="utf-8"
    ) == "generated"
    assert not (tmp_path / "project" / ".api-bootstrapper.json").exists()
