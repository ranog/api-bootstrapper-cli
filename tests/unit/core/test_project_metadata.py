import json
from pathlib import Path

import pytest

from api_bootstrapper_cli.core.project_metadata import (
    ProjectMetadata,
    ProjectMetadataStore,
)


def test_should_return_none_when_project_metadata_is_absent(tmp_path: Path) -> None:
    metadata = ProjectMetadataStore().read(tmp_path)

    assert metadata is None


def test_should_read_valid_schema_v1_project_metadata(tmp_path: Path) -> None:
    metadata_path = tmp_path / ".api-bootstrapper.json"
    metadata_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "profile": {
                    "identifier": "fastapi-postgres-api",
                    "version": "1.0.0",
                },
            }
        ),
        encoding="utf-8",
    )

    metadata = ProjectMetadataStore().read(tmp_path)

    assert metadata == ProjectMetadata(
        profile_identifier="fastapi-postgres-api", profile_version="1.0.0"
    )


@pytest.mark.parametrize(
    "payload",
    [
        {
            "schema_version": 2,
            "profile": {"identifier": "fastapi-api", "version": "1.0.0"},
        },
        {
            "schema_version": 1,
            "profile": {"identifier": "FastAPI-api", "version": "1.0.0"},
        },
        {
            "schema_version": 1,
            "profile": {"identifier": "fastapi-api", "version": "1.0"},
        },
        {
            "schema_version": 1,
            "profile": {"identifier": "fastapi-api", "version": "1.0.0"},
            "unexpected": True,
        },
    ],
)
def test_should_reject_project_metadata_that_does_not_match_schema_v1(
    payload: dict[str, object], tmp_path: Path
) -> None:
    (tmp_path / ".api-bootstrapper.json").write_text(
        json.dumps(payload), encoding="utf-8"
    )

    with pytest.raises(ValueError):
        ProjectMetadataStore().read(tmp_path)


def test_should_reject_invalid_project_metadata_json(tmp_path: Path) -> None:
    (tmp_path / ".api-bootstrapper.json").write_text("{invalid", encoding="utf-8")

    with pytest.raises(ValueError):
        ProjectMetadataStore().read(tmp_path)


def test_should_replace_project_metadata_without_leaving_temporary_files(
    tmp_path: Path,
) -> None:
    store = ProjectMetadataStore()
    initial_metadata = ProjectMetadata(
        profile_identifier="fastapi-postgres-api", profile_version="1.0.0"
    )
    expected_metadata = ProjectMetadata(
        profile_identifier="fastapi-postgres-api", profile_version="1.0.1"
    )
    store.write(tmp_path, initial_metadata)

    metadata_path = store.write(tmp_path, expected_metadata)

    assert metadata_path == tmp_path / ".api-bootstrapper.json"
    assert store.read(tmp_path) == expected_metadata
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        ".api-bootstrapper.json"
    ]
