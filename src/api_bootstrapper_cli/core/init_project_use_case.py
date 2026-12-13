from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from api_bootstrapper_cli.core.bootstrap_env_use_case import (
    BootstrapEnvironmentRequest,
    BootstrapEnvironmentUseCase,
)
from api_bootstrapper_cli.core.pre_commit_manager import PreCommitManager
from api_bootstrapper_cli.core.project_metadata import (
    ProjectMetadata,
    ProjectMetadataStore,
)
from api_bootstrapper_cli.core.project_profiles import (
    ArtifactResult,
    ProfileCatalog,
    ScaffoldFailure,
    get_installed_profile_catalog,
)
from api_bootstrapper_cli.core.protocols import ManagerChoice


BootstrapEnvironment = Callable[[BootstrapEnvironmentRequest], Any]
ConfigurePreCommit = Callable[[Path, ManagerChoice], Any]


class InitializationFailure(RuntimeError):
    def __init__(
        self,
        *,
        profile_identifier: str,
        step: str,
        completed_artifacts: tuple[ArtifactResult, ...],
        retry_hint: str,
    ) -> None:
        self.profile_identifier = profile_identifier
        self.step = step
        self.completed_artifacts = completed_artifacts
        self.retry_hint = retry_hint
        super().__init__(
            f"Initialization of profile '{profile_identifier}' failed during "
            f"{step}. {retry_hint}"
        )


@dataclass(frozen=True)
class InitializeProjectRequest:
    project_root: Path
    python_version: str
    manager: ManagerChoice
    install_dependencies: bool
    profile_identifier: str | None = None


@dataclass(frozen=True)
class InitializeProjectOutcome:
    profile_identifier: str
    profile_version: str
    metadata_path: Path
    artifacts: tuple[ArtifactResult, ...]
    next_steps: tuple[str, ...]


def _bootstrap_environment(request: BootstrapEnvironmentRequest) -> None:
    BootstrapEnvironmentUseCase().execute(request)


def _configure_pre_commit(project_root: Path, manager: ManagerChoice) -> None:
    PreCommitManager().create_config(project_root, manager)


class InitializeProjectUseCase:
    def __init__(
        self,
        catalog: ProfileCatalog | None = None,
        bootstrap_environment: BootstrapEnvironment = _bootstrap_environment,
        configure_pre_commit: ConfigurePreCommit = _configure_pre_commit,
        metadata_store: ProjectMetadataStore | None = None,
    ) -> None:
        self._catalog = catalog or get_installed_profile_catalog()
        self._bootstrap_environment = bootstrap_environment
        self._configure_pre_commit = configure_pre_commit
        self._metadata_store = metadata_store or ProjectMetadataStore()

    def execute(self, request: InitializeProjectRequest) -> InitializeProjectOutcome:
        profile = self._catalog.resolve(request.profile_identifier)
        recorded_metadata = self._metadata_store.read(request.project_root)
        if recorded_metadata is not None and (
            recorded_metadata.profile_identifier != profile.identifier
            or recorded_metadata.profile_version != profile.version
        ):
            raise ValueError(
                "Recorded profile "
                f"{recorded_metadata.profile_identifier} "
                f"({recorded_metadata.profile_version}) does not match installed "
                f"profile {profile.identifier} ({profile.version}). "
                "Automatic migration is not supported."
            )
        profile.validate_paths(request.project_root, request.manager)

        try:
            artifacts = profile.scaffold(
                request.project_root, request.manager, request.python_version
            )
        except ScaffoldFailure as error:
            raise InitializationFailure(
                profile_identifier=profile.identifier,
                step="scaffold",
                completed_artifacts=error.completed_artifacts,
                retry_hint="Resolve the scaffold issue and retry the command.",
            ) from error
        except Exception as error:
            raise InitializationFailure(
                profile_identifier=profile.identifier,
                step="scaffold",
                completed_artifacts=(),
                retry_hint="Resolve the scaffold issue and retry the command.",
            ) from error
        try:
            self._bootstrap_environment(
                BootstrapEnvironmentRequest(
                    project_root=request.project_root,
                    python_version=request.python_version,
                    install_dependencies=request.install_dependencies,
                    manager=request.manager,
                )
            )
        except Exception as error:
            raise InitializationFailure(
                profile_identifier=profile.identifier,
                step="environment",
                completed_artifacts=artifacts,
                retry_hint="Resolve the environment issue and retry the command.",
            ) from error
        try:
            self._configure_pre_commit(request.project_root, request.manager)
        except Exception as error:
            raise InitializationFailure(
                profile_identifier=profile.identifier,
                step="pre-commit",
                completed_artifacts=artifacts,
                retry_hint="Resolve the pre-commit issue and retry the command.",
            ) from error
        try:
            metadata_path = self._metadata_store.write(
                request.project_root,
                ProjectMetadata(
                    profile_identifier=profile.identifier,
                    profile_version=profile.version,
                ),
            )
        except Exception as error:
            raise InitializationFailure(
                profile_identifier=profile.identifier,
                step="metadata",
                completed_artifacts=artifacts,
                retry_hint="Resolve the metadata issue and retry the command.",
            ) from error

        return InitializeProjectOutcome(
            profile_identifier=profile.identifier,
            profile_version=profile.version,
            metadata_path=metadata_path,
            artifacts=artifacts,
            next_steps=(
                "Inspect .api-bootstrapper.json to confirm the applied profile.",
            ),
        )
