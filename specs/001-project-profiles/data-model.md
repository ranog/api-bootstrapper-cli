# Phase 1 Data Model: Project Profiles

## ProjectProfile

Immutable description and executable scaffold contract for one bundled project
starting point.

| Field | Type | Rules |
|---|---|---|
| `identifier` | `str` | Required, exact lowercase kebab-case, unique in a catalog |
| `version` | `str` | Required, strict numeric `MAJOR.MINOR.PATCH` |
| `purpose` | `str` | Required concise description for discovery output |
| `capabilities` | `tuple[str, ...]` | Required, non-empty, stable display order |
| `managed_paths` | `tuple[ManagedPath, ...]` | Predictable paths used for preflight and outcome reporting |
| `scaffold` | callable | Applies only this profile's bundled filesystem scaffold |

The initial instance is `fastapi-postgres-api` version `1.0.0`. A profile does not
install itself, access the CLI or discover remote implementations.

## ManagedPath

Expected shape and write policy for a path relative to the target project.

| Field | Type | Rules |
|---|---|---|
| `relative_path` | `Path` | Relative, normalized, cannot escape the target |
| `kind` | `FILE` or `DIRECTORY` | Expected filesystem kind |
| `policy` | `CREATE_ONLY`, `MERGE` or `REUSE` | Declares whether a controlled update is possible |
| `managers` | optional set of `ManagerChoice` | Restricts manager-specific expectations |

Validation rejects duplicate paths, absolute paths, `..` traversal and incompatible
declarations. Managed symlinks are rejected during preflight rather than followed.

## ProfileCatalog

Immutable installed set of profiles.

| Field | Type | Rules |
|---|---|---|
| `profiles` | ordered tuple of `ProjectProfile` | At least one; unique exact identifiers |
| `default_identifier` | `str` | Must resolve to one installed profile |

Public operations:

- list every profile in deterministic order;
- resolve an exact identifier;
- resolve the default when no identifier is supplied;
- report the sorted valid identifiers when resolution fails.

The catalog does not normalize, download or auto-select near matches.

## InitializeProjectRequest

Immutable application input constructed by the CLI adapter.

| Field | Type | Rules |
|---|---|---|
| `project_root` | `Path` | Target selected by the user |
| `python_version` | `str` | Required for initialization |
| `manager` | `ManagerChoice` | Existing `pyenv` or `uv` choice |
| `install_dependencies` | `bool` | Preserves the existing option contract |
| `profile_identifier` | `Optional[str]` | Exact explicit value or `None` for the catalog default |

Listing profiles is terminal CLI behavior and does not create an
`InitializeProjectRequest`.

## ProjectMetadata

Versioned, non-secret record stored at `.api-bootstrapper.json`.

| Field | Type | Rules |
|---|---|---|
| `schema_version` | `int` | Exactly `1` for this release |
| `profile_identifier` | `str` | Exact lowercase kebab-case identifier |
| `profile_version` | `str` | Exact strict SemVer used by the completed run |

The on-disk representation is defined by
[project-profile-metadata.schema.json](./contracts/project-profile-metadata.schema.json).
It records successful application, not ownership or byte-for-byte conformity of
preserved pre-existing files.

## ArtifactResult

Observable result for a known managed path.

| Field | Type | Rules |
|---|---|---|
| `relative_path` | `Path` | Relative to the project root |
| `state` | `CREATED`, `PRESERVED`, `UPDATED`, `SKIPPED` | Final observable classification |

`UPDATED` is only valid for declared merge policies. It must not be used for silent
template replacement.

## InitializationOutcome

Immutable successful application result.

| Field | Type | Rules |
|---|---|---|
| `profile_identifier` | `str` | Resolved selected profile |
| `profile_version` | `str` | Exact installed version applied |
| `metadata_path` | `Path` | `.api-bootstrapper.json` after atomic write |
| `artifacts` | `tuple[ArtifactResult, ...]` | Deterministic managed-path order |
| `next_steps` | `tuple[str, ...]` | Actionable CLI presentation values |

A successful outcome exists only after metadata is written. Failures return no
success outcome.

## InitializationFailure

Predictable application error translated by the CLI to exit code 1.

| Field | Type | Rules |
|---|---|---|
| `profile_identifier` | `Optional[str]` | Selected value when resolution reached it |
| `step` | `str` | Validation, scaffold, environment, pre-commit or metadata |
| `message` | `str` | Actionable, non-sensitive summary |
| `completed_artifacts` | `tuple[ArtifactResult, ...]` | Safe observable work completed before failure |
| `retry_hint` | `str` | Correct cause and rerun; never promises rollback |

The underlying exception remains chained for diagnostics.

## State transitions

```text
REQUESTED
   |
   v
PROFILE_RESOLVED
   |
   v
METADATA_VALIDATED ---- mismatch/invalid ----> REJECTED_NO_CHANGES
   |
   v
PATHS_PREFLIGHTED ----- conflict ------------> REJECTED_NO_CHANGES
   |
   v
SCAFFOLD_APPLIED
   |
   v
ENVIRONMENT_CONFIGURED
   |
   v
HOOKS_CONFIGURED
   |
   v
METADATA_RECORDED ---- atomic write failure -> RETRYABLE_PARTIAL
   |
   v
COMPLETED
```

A failure after mutation transitions to `RETRYABLE_PARTIAL`. Safe artifacts remain,
metadata is absent unless it came from an earlier matching successful run, and the
next invocation revalidates the current filesystem. No transition performs automatic
profile migration or external rollback.

## Metadata compatibility matrix

| Existing metadata | Selected installed profile | Result before mutation |
|---|---|---|
| Absent | Any valid installed profile | Continue as legacy or partial target |
| Valid, same identifier and version | Same | Continue idempotently |
| Valid, different identifier | Any other | Fail and report both identifiers |
| Valid, same identifier, different version | Newer or older | Fail and report both versions |
| Invalid JSON/schema/version | Any | Fail with repair guidance |
