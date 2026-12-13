# Implementation Plan: Project Profiles

**Branch**: `001-project-profiles` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-project-profiles/spec.md`

## Summary

Introduce a bundled, versioned project-profile catalog while preserving the current
`init` capabilities as the default `fastapi-postgres-api` profile. The CLI will add
explicit profile selection and an eager, side-effect-free listing option. A new
`InitializeProjectUseCase` will validate the selected profile, persisted project
metadata and predictable path conflicts before coordinating the existing generators,
environment bootstrap and pre-commit manager. The implementation will reuse the
current templates, preserve user-owned content, record profile metadata only after a
successful run and support recovery through idempotent retry rather than rollback.

## Technical Context

**Language/Version**: Python 3.12 and 3.13

**Primary Dependencies**: Typer 0.24, Click 8.3, Rich 14.3; Python standard library
for JSON metadata and semantic-version validation

**Storage**: Local generated project files plus version-controlled
`.api-bootstrapper.json` metadata; no database or remote catalog

**Testing**: pytest 9 with unit, integration and end-to-end suites; Ruff and strict
MyPy as quality gates

**Target Platform**: POSIX CLI environments declared by the project (Linux and
macOS)

**Project Type**: Single Python CLI package with an existing optional HTTP adapter;
this feature changes only the CLI/application flow

**Performance Goals**: Profile listing performs no shell calls, network access or
target writes; initialization remains dominated by the selected external environment
and dependency tools

**Constraints**: Offline profile discovery; exact case-sensitive identifiers;
preserve public commands and aliases; no overwrite of user content; no rollback
promise for external tools; metadata written atomically after successful completion

**Scale/Scope**: One bundled default profile in this release, one local target per
invocation, and a deterministic catalog that can accept additional bundled profiles
without a plugin framework

## Constitution Check

### Gate before Phase 0 research

| Principle | Planned compliance | Status |
|---|---|---|
| I. Thin Interfaces, Cohesive Application | `commands/init.py` will parse/render only; `InitializeProjectUseCase` will coordinate core collaborators without importing `commands/` or `api/`. | PASS |
| II. Stable and Explicit Contracts | Existing options and aliases remain; profiles have exact identifiers, SemVer, a default, validation, predictable errors and persisted version metadata. | PASS |
| III. Test-First and Observable Behavior | Implementation tasks will begin with public AAA tests for CLI, use case, filesystem and retry behavior; private helpers will not be tested directly. | PASS |
| IV. Isolated IO and External Tools | Existing `files.py`, `BootstrapEnvironmentUseCase` and `PreCommitManager` remain the IO boundaries; metadata gets a dedicated atomic store. | PASS |
| V. Simplicity and Incremental Evolution | The first release uses concrete immutable models and a callable catalog, reuses current templates and excludes plugins, remote profiles, automatic profile migration and rollback. | PASS |

### Re-check after Phase 1 design

| Principle | Design evidence | Status |
|---|---|---|
| I. Thin Interfaces, Cohesive Application | The CLI contract delegates creation to one request/response use case; listing is a terminal catalog read. | PASS |
| II. Stable and Explicit Contracts | [CLI contract](./contracts/cli.md), [metadata schema](./contracts/project-profile-metadata.schema.json) and [data model](./data-model.md) define inputs, outputs, conflicts and version mismatch behavior. | PASS |
| III. Test-First and Observable Behavior | The quickstart and research define public RED scenarios for default equivalence, listing, unknown profiles, conflicts, metadata and retry. | PASS |
| IV. Isolated IO and External Tools | Preflight occurs before mutation; known filesystem effects are reported, and non-reversible environment/hook effects are explicitly outside rollback guarantees. | PASS |
| V. Simplicity and Incremental Evolution | No new package hierarchy, profile protocol, template engine, dependency or HTTP endpoint is introduced. | PASS |

## Project Structure

### Documentation (this feature)

```text
specs/001-project-profiles/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   └── project-profile-metadata.schema.json
└── tasks.md                 # Created later by $speckit-tasks
```

### Source Code (repository root)

```text
src/api_bootstrapper_cli/
├── cli.py                                  # Existing command registration
├── commands/
│   └── init.py                             # Thin CLI adapter and eager listing
└── core/
    ├── bootstrap_env_use_case.py           # Existing environment collaborator
    ├── files.py                            # Existing generators, narrowly adjusted
    ├── init_project_use_case.py            # New orchestration request/response
    ├── pre_commit_manager.py               # Existing hooks collaborator
    ├── project_metadata.py                 # New atomic metadata boundary
    └── project_profiles.py                 # New models, manifest and catalog

tests/
├── unit/
│   ├── commands/test_init.py               # Public CLI behavior
│   └── core/
│       ├── test_init_project_use_case.py
│       ├── test_project_metadata.py
│       └── test_project_profiles.py
├── integration/
│   └── test_project_profile_generation.py  # Real temporary filesystem
└── e2e/
    └── test_cli_commands.py                # Critical user flows

README.md                                   # Profile usage and metadata
docs/architecture.md                        # Implemented init/profile flow
```

**Structure Decision**: Keep the current single-package structure and its
responsibility-based `core/` organization. Add only the profile contract, metadata
boundary and orchestration use case required by this feature. Reuse the existing
environment, pre-commit and filesystem components instead of introducing physical
application/domain/infrastructure packages or extracting all templates at once.

## Complexity Tracking

No constitution violations require an exception.
