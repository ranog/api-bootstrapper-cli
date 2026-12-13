from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from api_bootstrapper_cli.core.files import (
    create_docker_compose,
    create_dockerfile,
    create_env_example,
    create_makefile,
    create_project_structure,
    update_gitignore,
)
from api_bootstrapper_cli.core.protocols import ManagerChoice


class PathKind(str, Enum):
    FILE = "file"
    DIRECTORY = "directory"


class WritePolicy(str, Enum):
    CREATE_ONLY = "create_only"
    MERGE = "merge"
    REUSE = "reuse"


class ArtifactState(str, Enum):
    CREATED = "created"
    PRESERVED = "preserved"
    UPDATED = "updated"
    SKIPPED = "skipped"


_IDENTIFIER_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


def _validate_relative_path(relative_path: Path) -> None:
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("Managed paths must be relative to the project root.")


@dataclass(frozen=True)
class ManagedPath:
    relative_path: Path
    kind: PathKind
    policy: WritePolicy
    managers: frozenset[ManagerChoice] | None = None
    owner: str = ""

    def __post_init__(self) -> None:
        _validate_relative_path(self.relative_path)

        if not isinstance(self.kind, PathKind):
            raise ValueError("Managed path kind must be a PathKind.")

        if not isinstance(self.policy, WritePolicy):
            raise ValueError("Managed path policy must be a WritePolicy.")

        if self.managers is not None and (
            not self.managers
            or not all(isinstance(manager, ManagerChoice) for manager in self.managers)
        ):
            raise ValueError("Managed path managers must contain ManagerChoice values.")

        if not isinstance(self.owner, str):
            raise ValueError("Managed path owner must be a string.")


@dataclass(frozen=True)
class ArtifactResult:
    relative_path: Path
    state: ArtifactState

    def __post_init__(self) -> None:
        _validate_relative_path(self.relative_path)

        if not isinstance(self.state, ArtifactState):
            raise ValueError("Artifact state must be an ArtifactState.")


class ScaffoldFailure(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        completed_artifacts: tuple[ArtifactResult, ...],
    ) -> None:
        self.completed_artifacts = completed_artifacts
        super().__init__(message)


@dataclass(frozen=True)
class ProjectProfile:
    identifier: str
    version: str
    purpose: str
    capabilities: tuple[str, ...]
    managed_paths: tuple[ManagedPath, ...]
    scaffold: Callable[..., tuple[ArtifactResult, ...]]

    def __post_init__(self) -> None:
        if not _IDENTIFIER_PATTERN.fullmatch(self.identifier):
            raise ValueError("Profile identifier must be lowercase kebab-case.")

        if not _VERSION_PATTERN.fullmatch(self.version):
            raise ValueError("Profile version must use MAJOR.MINOR.PATCH.")

        if not self.purpose.strip():
            raise ValueError("Profile purpose is required.")

        if not self.capabilities or any(
            not capability.strip() for capability in self.capabilities
        ):
            raise ValueError("Profile capabilities must contain non-empty values.")

        if not self.managed_paths:
            raise ValueError("Profile managed paths are required.")

        if len({path.relative_path for path in self.managed_paths}) != len(
            self.managed_paths
        ):
            raise ValueError("Profile managed paths must be unique.")

        if not callable(self.scaffold):
            raise ValueError("Profile scaffold must be callable.")

    def validate_paths(self, project_root: Path, manager: ManagerChoice) -> None:
        for managed_path in self.managed_paths:
            if managed_path.relative_path == Path(".git/hooks"):
                continue
            if (
                managed_path.managers is not None
                and manager not in managed_path.managers
            ):
                continue

            path = project_root / managed_path.relative_path
            if path.is_symlink():
                raise ValueError(
                    f"Managed path conflict at {path}: symlinks are not supported. "
                    "Replace it with the expected path type and retry."
                )
            if not path.exists():
                continue
            if managed_path.kind == PathKind.DIRECTORY and not path.is_dir():
                raise ValueError(
                    f"Managed path conflict at {path}: expected a directory. "
                    "Replace it with a directory and retry."
                )
            if managed_path.kind == PathKind.FILE and not path.is_file():
                raise ValueError(
                    f"Managed path conflict at {path}: expected a file. "
                    "Replace it with a file and retry."
                )


@dataclass(frozen=True)
class ProfileCatalog:
    profiles: tuple[ProjectProfile, ...]
    default_identifier: str

    def __post_init__(self) -> None:
        if not self.profiles:
            raise ValueError("Profile catalog must contain at least one profile.")

        identifiers = tuple(profile.identifier for profile in self.profiles)
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Profile catalog identifiers must be unique.")

        if self.default_identifier not in identifiers:
            raise ValueError(
                "Profile catalog default must identify an installed profile."
            )

        object.__setattr__(
            self,
            "profiles",
            tuple(sorted(self.profiles, key=lambda profile: profile.identifier)),
        )

    def resolve(self, identifier: str | None = None) -> ProjectProfile:
        selected_identifier = (
            self.default_identifier if identifier is None else identifier
        )

        for profile in self.profiles:
            if profile.identifier == selected_identifier:
                return profile

        available_identifiers = ", ".join(
            profile.identifier for profile in self.profiles
        )
        raise ValueError(
            f"Unknown profile '{selected_identifier}'. "
            f"Available profiles: {available_identifiers}."
        )


_FASTAPI_POSTGRES_API_MANIFEST = (
    ManagedPath(
        Path("."),
        PathKind.DIRECTORY,
        WritePolicy.REUSE,
        owner="initialization use case",
    ),
    ManagedPath(
        Path("src"), PathKind.DIRECTORY, WritePolicy.REUSE, owner="profile scaffold"
    ),
    ManagedPath(
        Path("src/__init__.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("src/main.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("src/database.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("src/models.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("src/schemas.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests"), PathKind.DIRECTORY, WritePolicy.REUSE, owner="profile scaffold"
    ),
    ManagedPath(
        Path("tests/unit"),
        PathKind.DIRECTORY,
        WritePolicy.REUSE,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/integration"),
        PathKind.DIRECTORY,
        WritePolicy.REUSE,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/e2e"),
        PathKind.DIRECTORY,
        WritePolicy.REUSE,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/__init__.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/conftest.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/unit/__init__.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/integration/__init__.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/integration/test_api_flow.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("tests/e2e/__init__.py"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("Makefile"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("Dockerfile"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path("docker-compose.yml"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path(".env.example"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="profile scaffold",
    ),
    ManagedPath(
        Path(".gitignore"), PathKind.FILE, WritePolicy.MERGE, owner="profile scaffold"
    ),
    ManagedPath(
        Path(".python-version"),
        PathKind.FILE,
        WritePolicy.MERGE,
        owner="Python environment manager",
    ),
    ManagedPath(
        Path(".venv"), PathKind.DIRECTORY, WritePolicy.REUSE, owner="dependency manager"
    ),
    ManagedPath(
        Path("pyproject.toml"),
        PathKind.FILE,
        WritePolicy.MERGE,
        owner="dependency manager and pre-commit manager",
    ),
    ManagedPath(
        Path("poetry.lock"),
        PathKind.FILE,
        WritePolicy.REUSE,
        frozenset({ManagerChoice.pyenv}),
        "Poetry",
    ),
    ManagedPath(
        Path("uv.lock"),
        PathKind.FILE,
        WritePolicy.REUSE,
        frozenset({ManagerChoice.uv}),
        "uv",
    ),
    ManagedPath(
        Path(".vscode"), PathKind.DIRECTORY, WritePolicy.REUSE, owner="editor writer"
    ),
    ManagedPath(
        Path(".vscode/settings.json"),
        PathKind.FILE,
        WritePolicy.MERGE,
        owner="editor writer",
    ),
    ManagedPath(
        Path(".pre-commit-config.yaml"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="pre-commit manager",
    ),
    ManagedPath(
        Path(".git/hooks"),
        PathKind.DIRECTORY,
        WritePolicy.REUSE,
        owner="external pre-commit command",
    ),
    ManagedPath(
        Path(".api-bootstrapper.json"),
        PathKind.FILE,
        WritePolicy.CREATE_ONLY,
        owner="metadata store",
    ),
)

_SCAFFOLD_PATHS = (
    Path("src"),
    Path("src/__init__.py"),
    Path("src/main.py"),
    Path("src/database.py"),
    Path("src/models.py"),
    Path("src/schemas.py"),
    Path("tests"),
    Path("tests/unit"),
    Path("tests/integration"),
    Path("tests/e2e"),
    Path("tests/__init__.py"),
    Path("tests/conftest.py"),
    Path("tests/unit/__init__.py"),
    Path("tests/integration/__init__.py"),
    Path("tests/integration/test_api_flow.py"),
    Path("tests/e2e/__init__.py"),
    Path("Makefile"),
    Path("Dockerfile"),
    Path("docker-compose.yml"),
    Path(".env.example"),
)


def _scaffold_fastapi_postgres_api(
    project_root: Path, manager: ManagerChoice, python_version: str
) -> tuple[ArtifactResult, ...]:
    existed_before = {
        relative_path: (project_root / relative_path).exists()
        for relative_path in _SCAFFOLD_PATHS
    }
    gitignore_path = project_root / ".gitignore"
    gitignore_before = gitignore_path.read_bytes() if gitignore_path.exists() else None

    try:
        create_project_structure(project_root)
        create_makefile(project_root, manager=manager)
        create_dockerfile(project_root, python_version=python_version)
        create_docker_compose(project_root)
        create_env_example(project_root)
        update_gitignore(project_root)
    except Exception as error:
        completed_artifacts = tuple(
            ArtifactResult(relative_path, ArtifactState.CREATED)
            for relative_path in _SCAFFOLD_PATHS
            if not existed_before[relative_path]
            and (project_root / relative_path).exists()
        )
        if gitignore_before is not None and gitignore_path.exists():
            try:
                if gitignore_path.read_bytes() != gitignore_before:
                    completed_artifacts = (
                        *completed_artifacts,
                        ArtifactResult(Path(".gitignore"), ArtifactState.UPDATED),
                    )
            except OSError:
                pass
        raise ScaffoldFailure(
            "The profile scaffold could not be completed.",
            completed_artifacts=completed_artifacts,
        ) from error

    scaffold_results = tuple(
        ArtifactResult(
            relative_path=relative_path,
            state=ArtifactState.PRESERVED
            if existed_before[relative_path]
            else ArtifactState.CREATED,
        )
        for relative_path in _SCAFFOLD_PATHS
    )
    if gitignore_before is None:
        gitignore_result = ArtifactResult(Path(".gitignore"), ArtifactState.SKIPPED)
    elif gitignore_path.read_bytes() == gitignore_before:
        gitignore_result = ArtifactResult(Path(".gitignore"), ArtifactState.PRESERVED)
    else:
        gitignore_result = ArtifactResult(Path(".gitignore"), ArtifactState.UPDATED)

    return (*scaffold_results, gitignore_result)


def get_installed_profile_catalog() -> ProfileCatalog:
    profile = ProjectProfile(
        identifier="fastapi-postgres-api",
        version="1.0.0",
        purpose="Bootstrap a FastAPI API with PostgreSQL.",
        capabilities=(
            "FastAPI application",
            "PostgreSQL service",
            "Alembic dependency",
            "Container configuration",
            "Environment example",
            "Development commands",
            "Quality hooks",
            "Automated test structure",
        ),
        managed_paths=_FASTAPI_POSTGRES_API_MANIFEST,
        scaffold=_scaffold_fastapi_postgres_api,
    )
    return ProfileCatalog(profiles=(profile,), default_identifier=profile.identifier)
