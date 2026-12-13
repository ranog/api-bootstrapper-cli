---
name: api-bootstrapper-add-project-profile
description: Add or evolve a bundled, versioned project profile while preserving safe initialization and compatibility. Use for profile catalog and scaffold changes, not for running init or integrating an external tool.
---
# API Bootstrapper Add Project Profile

Use this skill to extend the installed profile catalog without weakening validation,
idempotency, or the existing `init` contract.

## Inputs

- `profile_identifier`: Exact lowercase kebab-case public identifier.
- `profile_version`: Strict `MAJOR.MINOR.PATCH` contract version.
- `purpose`: Concise user-facing purpose.
- `capabilities`: Observable project capabilities provided by the profile.
- `change_kind`: `new`, `compatible`, or `breaking`.
- `make_default`: Whether this profile should become the catalog default. Defaults to
  `false`.

Read [references/parameters-and-errors.md](references/parameters-and-errors.md)
before designing the profile.

## Execution Contract

1. Inspect the current public contracts and real consumers:
- `ProjectProfile`, `ProfileCatalog`, managed-path policies, and installed catalog.
- `InitializeProjectUseCase`, project metadata, and the thin `init` adapter.
- Existing scaffold generators, environment managers, tests, and documentation.

2. Define observable behavior before implementation:
- State whether the change adds a profile or changes an existing contract.
- Justify the semantic-version change.
- List capabilities, required inputs, managed paths, ownership, manager conditions,
  and expected retry behavior.
- Preserve the existing default unless changing it is explicitly requested.

3. Design the smallest compatible extension:
- Reuse existing generators and IO boundaries where their contracts fit.
- Keep identifiers exact and case-sensitive; never normalize or silently fall back.
- Keep manifests relative and unique, with an explicit `PathKind`, `WritePolicy`,
  owner, and manager restriction when applicable.
- Do not introduce a plugin system, remote catalog, template engine, protocol, or
  automatic migration without a separate demonstrated requirement.

4. Add the smallest public AAA test and confirm RED:
- Unit tests cover profile/catalog validation and use-case orchestration.
- Integration tests cover the real temporary filesystem, authoritative manifest,
  idempotency, conflicts, and partial scaffold recovery.
- CLI or end-to-end tests cover listing, selection, actionable failures, and the
  affected compatibility matrix.
- Test behavior through public contracts; replace only injectable external limits.

5. Before mutating production code, present:
- Acceptance criteria and confirmed RED evidence.
- Files to change and the minimal implementation.
- Versioning, compatibility, and operational risks.
- Prompt: `Proceed? (yes/no)`.

6. After confirmation, implement one behavior at a time:
- Validate catalog, profile, metadata, and managed paths before target mutation.
- Preserve `CREATE_ONLY` content, make `MERGE` updates additive and idempotent, and
  respect existing contracts for `REUSE` paths.
- Record metadata atomically only after successful completion.
- On partial failure, preserve safe artifacts, expose the failed step and completed
  artifacts, and support retry without promising rollback of external side effects.

7. Validate and document:
- Run focused tests after each GREEN, then the affected unit, integration, and
  end-to-end suites.
- Run `make format`, `make test`, and `make check`; run `make validate-skills` only
  when skill distribution changed.
- Update profile usage, metadata/version behavior, retry limits, and architecture
  documentation when their public contract changed.

8. Report:
- `Profile contract and version decision`
- `Files changed`
- `Tests and validation results`
- `Compatibility and evidence limits`
- `Documentation impact`
