from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


_IDENTIFIER_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_METADATA_FILENAME = ".api-bootstrapper.json"


@dataclass(frozen=True)
class ProjectMetadata:
    profile_identifier: str
    profile_version: str
    schema_version: int = 1

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError("Project metadata schema version must be 1.")

        if not _IDENTIFIER_PATTERN.fullmatch(self.profile_identifier):
            raise ValueError("Project metadata profile identifier is invalid.")

        if not _VERSION_PATTERN.fullmatch(self.profile_version):
            raise ValueError("Project metadata profile version is invalid.")


class ProjectMetadataStore:
    def read(self, project_root: Path) -> ProjectMetadata | None:
        metadata_path = project_root / _METADATA_FILENAME
        if not metadata_path.exists():
            return None

        try:
            payload = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid project metadata at {metadata_path}.") from error

        return self._parse(payload, metadata_path)

    def write(self, project_root: Path, metadata: ProjectMetadata) -> Path:
        metadata_path = project_root / _METADATA_FILENAME
        payload = {
            "schema_version": metadata.schema_version,
            "profile": {
                "identifier": metadata.profile_identifier,
                "version": metadata.profile_version,
            },
        }
        temporary_path: Path | None = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=project_root,
                prefix=f".{_METADATA_FILENAME}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(payload, temporary_file, indent=2)
                temporary_file.write("\n")
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            temporary_path.replace(metadata_path)
        except OSError:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise

        return metadata_path

    @staticmethod
    def _parse(payload: Any, metadata_path: Path) -> ProjectMetadata:
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version",
            "profile",
        }:
            raise ValueError(f"Invalid project metadata schema at {metadata_path}.")

        schema_version = payload["schema_version"]
        profile = payload["profile"]
        if not isinstance(profile, dict) or set(profile) != {"identifier", "version"}:
            raise ValueError(f"Invalid project metadata schema at {metadata_path}.")

        identifier = profile["identifier"]
        version = profile["version"]
        if (
            not isinstance(schema_version, int)
            or not isinstance(identifier, str)
            or not isinstance(version, str)
        ):
            raise ValueError(f"Invalid project metadata schema at {metadata_path}.")

        try:
            return ProjectMetadata(
                schema_version=schema_version,
                profile_identifier=identifier,
                profile_version=version,
            )
        except ValueError as error:
            raise ValueError(
                f"Invalid project metadata schema at {metadata_path}."
            ) from error
