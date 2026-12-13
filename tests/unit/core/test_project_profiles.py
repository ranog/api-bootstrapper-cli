from collections.abc import Callable
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import cast

import pytest

from api_bootstrapper_cli.core.project_profiles import (
    ArtifactResult,
    ArtifactState,
    ManagedPath,
    PathKind,
    ProfileCatalog,
    ProjectProfile,
    WritePolicy,
)


def scaffold(_: Path) -> tuple[ArtifactResult, ...]:
    return ()


def make_profile(
    identifier: str = "fastapi-postgres-api",
    version: str = "1.0.0",
    purpose: str = "Bootstrap a FastAPI and PostgreSQL API.",
    capabilities: tuple[str, ...] = ("FastAPI", "PostgreSQL"),
    managed_paths: tuple[ManagedPath, ...] | None = None,
    profile_scaffold: object = scaffold,
) -> ProjectProfile:
    return ProjectProfile(
        identifier=identifier,
        version=version,
        purpose=purpose,
        capabilities=capabilities,
        managed_paths=managed_paths
        if managed_paths is not None
        else (
            ManagedPath(
                relative_path=Path("src/main.py"),
                kind=PathKind.FILE,
                policy=WritePolicy.CREATE_ONLY,
            ),
        ),
        scaffold=cast(Callable[..., tuple[ArtifactResult, ...]], profile_scaffold),
    )


@pytest.mark.parametrize(
    ("identifier", "version", "purpose", "capabilities", "profile_scaffold"),
    [
        ("", "1.0.0", "Bootstrap an API.", ("FastAPI",), scaffold),
        ("FastAPI-api", "1.0.0", "Bootstrap an API.", ("FastAPI",), scaffold),
        ("fastapi-api", "1.0", "Bootstrap an API.", ("FastAPI",), scaffold),
        ("fastapi-api", "01.0.0", "Bootstrap an API.", ("FastAPI",), scaffold),
        ("fastapi-api", "1.0.0", "", ("FastAPI",), scaffold),
        ("fastapi-api", "1.0.0", "Bootstrap an API.", (), scaffold),
        ("fastapi-api", "1.0.0", "Bootstrap an API.", ("FastAPI",), None),
    ],
)
def test_should_reject_profile_with_invalid_required_metadata(
    identifier: str,
    version: str,
    purpose: str,
    capabilities: tuple[str, ...],
    profile_scaffold: object,
) -> None:
    with pytest.raises(ValueError):
        make_profile(
            identifier=identifier,
            version=version,
            purpose=purpose,
            capabilities=capabilities,
            profile_scaffold=profile_scaffold,
        )


@pytest.mark.parametrize(
    "relative_path",
    [Path("/tmp/main.py"), Path("../main.py"), Path("src/../../main.py")],
)
def test_should_reject_managed_path_that_can_escape_the_project(
    relative_path: Path,
) -> None:
    with pytest.raises(ValueError):
        ManagedPath(
            relative_path=relative_path,
            kind=PathKind.FILE,
            policy=WritePolicy.CREATE_ONLY,
        )


def test_should_reject_profile_without_an_authoritative_unique_manifest() -> None:
    managed_path = ManagedPath(
        relative_path=Path("src/main.py"),
        kind=PathKind.FILE,
        policy=WritePolicy.CREATE_ONLY,
    )

    with pytest.raises(ValueError):
        make_profile(managed_paths=())

    with pytest.raises(ValueError):
        make_profile(managed_paths=(managed_path, managed_path))


def test_should_expose_immutable_artifact_and_profile_values() -> None:
    artifact = ArtifactResult(
        relative_path=Path("src/main.py"), state=ArtifactState.CREATED
    )
    profile = make_profile()

    with pytest.raises(FrozenInstanceError):
        setattr(artifact, "state", ArtifactState.PRESERVED)

    with pytest.raises(FrozenInstanceError):
        setattr(profile, "purpose", "Changed purpose")


def test_should_order_catalog_and_resolve_its_single_default() -> None:
    default_profile = make_profile()
    worker_profile = make_profile(identifier="worker-api")

    catalog = ProfileCatalog(
        profiles=(worker_profile, default_profile),
        default_identifier=default_profile.identifier,
    )

    assert catalog.profiles == (default_profile, worker_profile)
    assert catalog.resolve() == default_profile
    assert catalog.resolve("worker-api") == worker_profile


def test_should_reject_an_explicitly_empty_profile_identifier() -> None:
    profile = make_profile()
    catalog = ProfileCatalog(profiles=(profile,), default_identifier=profile.identifier)

    with pytest.raises(ValueError, match="Unknown profile ''"):
        catalog.resolve("")


def test_should_reject_catalog_with_duplicate_profiles_or_unknown_default() -> None:
    profile = make_profile()

    with pytest.raises(ValueError):
        ProfileCatalog(
            profiles=(profile, profile), default_identifier=profile.identifier
        )

    with pytest.raises(ValueError):
        ProfileCatalog(profiles=(profile,), default_identifier="unknown-profile")
