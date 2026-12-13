# Phase 0 Research: Project Profiles

All technical unknowns raised by the feature specification are resolved below.

## 1. Profile contract and catalog

**Decision**: Represent a profile with an immutable concrete `ProjectProfile`
dataclass containing its exact identifier, semantic version, purpose, capabilities,
managed-path manifest and scaffold callable. Store profiles in an immutable,
deterministically ordered `ProfileCatalog` with one explicit default.

Catalog construction rejects empty required metadata, invalid SemVer, invalid or
duplicate managed paths, a non-callable scaffold, duplicate identifiers and an
unresolvable default before target IO. Bundled profiles have no separate runtime
"unavailable" state: a definition is either valid and installed or rejected while
building the catalog.

**Rationale**: This gives the first profile a typed and validated public contract,
supports dependency injection in tests and allows another bundled profile to be
added through composition. Only one implementation exists today, so a new
`Protocol`, abstract base class or package hierarchy would not improve substitutability.

**Alternatives considered**:

- A dictionary of untyped metadata was rejected because it cannot enforce unique
  identifiers, a valid default or SemVer.
- A base class or `Protocol` per profile was rejected as premature with one concrete
  behavior.
- Runtime plugins, entry-point discovery and remote catalogs were rejected as out of
  scope and incompatible with offline deterministic discovery.

## 2. Application orchestration

**Decision**: Introduce `InitializeProjectUseCase` with immutable request, outcome,
artifact-result and failure types. It will resolve the profile, validate metadata and
known path conflicts before mutation, run the profile scaffold, call
`BootstrapEnvironmentUseCase`, call the public `PreCommitManager` behavior and write
metadata last. These collaborators will be injected as concrete factories or
callables, without adding one-implementation protocols. `commands/init.py` will only
parse options, display the selected summary, invoke the use case and render its
outcome or error.

**Rationale**: The current command coordinates filesystem functions and calls other
Typer commands. A use case removes CLI coupling and makes retry, failure-step and
manager propagation testable through a public API without a broad architecture
rewrite.

**Alternatives considered**:

- Keeping orchestration in `commands/init.py` was rejected because it would continue
  the known architecture exception and duplicate validation.
- Calling `bootstrap_env()` or `add_pre_commit()` from the use case was rejected
  because those are CLI adapters that render output and translate errors to
  `typer.Exit`.
- Moving to new `application/`, `domain/` and `infrastructure/` packages was rejected
  because the repository already separates these responsibilities inside `core/`.

## 3. CLI listing without creation inputs

**Decision**: Keep `--python` required for initialization and implement
`--list-profiles` as an eager Typer/Click option callback. The callback will guard
`ctx.resilient_parsing`, read only the installed catalog, render every profile in
stable order and exit successfully. Initialization-only options are ignored whenever
the eager flag is present.

**Rationale**: Typer evaluates a required option before entering the command body.
An eager callback permits `init --list-profiles` without weakening the existing
required-option contract, help text or missing-option error. This behavior was
verified against the installed Typer version.

**Alternatives considered**:

- Changing `python` to `str | None` was rejected because it changes public help and
  validation semantics solely to support a terminal action.
- Handling listing inside `init()` was rejected because Click would reject a missing
  `--python` first.
- Adding only a new `profiles list` command was rejected because it would not satisfy
  the specified `init --list-profiles` contract.
- Modeling profile identifiers as an enum was rejected because catalog validation can
  provide a better actionable error and remains extensible.

## 4. Identity and versioning

**Decision**: Use the exact, case-sensitive identifier `fastapi-postgres-api` and
profile version `1.0.0`. Identifiers must be lowercase kebab-case. Versions must be
strict `MAJOR.MINOR.PATCH` numeric values in this release, validated with a small
standard-library regular expression; prerelease and build metadata are not accepted.

**Rationale**: Exact identifiers prevent silent fallback. Strict SemVer satisfies the
approved contract without adding a dependency. MAJOR denotes an incompatible
profile-contract change, MINOR an additive compatible capability and PATCH a
compatible correction.

**Alternatives considered**:

- Trimming or lowercasing input was rejected because it silently changes a public
  identifier.
- Adding a SemVer package was rejected because the required subset is small and
  deterministic.
- Coupling the profile version to the CLI package version was rejected because the
  contracts evolve independently.

## 5. Persisted project metadata

**Decision**: After a completely successful initialization, atomically write the
version-controlled, non-secret file `.api-bootstrapper.json` with schema version 1,
the exact profile identifier and the exact profile version. Read and validate this
file before any mutation on later runs.

**Rationale**: A namespaced JSON file is visible, portable, uses the standard library
and can evolve independently through `schema_version`. Writing it last prevents a
partial run from being reported as complete. Atomic replace avoids a truncated
success marker.

**Behavior**:

- No metadata: preserve existing content, create safe missing artifacts and write
  metadata only after success.
- Same identifier and version: allow idempotent retry.
- Different identifier or version: report both installed and recorded values and
  stop before mutation; never migrate automatically.
- Invalid or unsupported metadata: return an actionable validation error before
  mutation.

**Alternatives considered**:

- Storing metadata in `pyproject.toml` was rejected because that file is owned and
  rewritten by dependency managers.
- Hiding metadata in a user-level cache was rejected because it would not travel with
  the generated project.
- Writing metadata at the start or after each step was rejected because it could
  claim successful application after a partial failure.

## 6. Conflict handling, idempotency and recovery

**Decision**: Before the first write, inspect the selected profile's known managed
paths, including manager-conditional paths. Missing paths are allowed; a file at a
file path and a directory at a directory path may be preserved or reused. A file at
a required directory path, a directory at a required file path, or a symlink at a
managed path is a safe conflict and stops the run. Existing file contents are never
replaced merely because they differ from bundled templates.

The authoritative list of paths, kinds, ownership, manager conditions and preflight
coverage is the `ManagedPath` table in `data-model.md`. `CREATE_ONLY` content and
user-owned files are byte-preserved; `MERGE` permits only owned-field or additive
idempotent updates; `REUSE` delegates contents to an existing external-tool contract
after predictable type validation. External Git hooks are validated by their command
boundary because their location can be indirect.

The outcome will classify observable managed artifacts as `created`, `preserved`,
`updated` or `skipped`. Controlled additive changes must be explicit. In particular,
the profile may create or preserve `.env.example`, but it must not rewrite
user-owned `.env.local` or `.env.testing` files.

On a later failure, completed safe artifacts remain. The failure identifies the
profile, failed step, completed artifact results and an actionable retry. A new run
re-evaluates the filesystem and fills only missing safe artifacts. It does not use a
journal, checkpoint log or transactional rollback.

**Rationale**: Existing generators already preserve most files. A deterministic
preflight closes file-versus-directory and symlink gaps before partial generation.
Retry matches the clarified product behavior and acknowledges that dependency tools,
lockfiles, virtual environments and Git hooks cannot be rolled back reliably.

**Alternatives considered**:

- Overwriting files whose contents differ from the templates was rejected as unsafe.
- Transactional rollback was rejected because shell tools have non-transactional
  side effects.
- Per-step persisted checkpoints were rejected because deterministic filesystem
  inspection is sufficient for this scope.
- Concurrent initialization of the same target is explicitly outside this release.

## 7. Reuse of the current scaffold

**Decision**: Keep the existing FastAPI/PostgreSQL templates and generator functions
in `core/files.py`. The first profile will compose them through a small scaffold
callable and make only the narrow return-value or preservation changes needed for
artifact reporting and the approved conflict contract.

The current migration foundation means that Alembic is present in the generated
dependency configuration. Creating `alembic.ini` and the `alembic/` directory remains
the responsibility of the existing `add-alembic` command. Runnable output is proven
by executing the generated health and CRUD tests; PostgreSQL availability is exposed
by the generated Docker Compose service.

**Rationale**: The current output is the compatibility baseline. Extracting every
template into a new engine before a second profile exists would increase regression
risk without adding user value.

**Alternatives considered**:

- Moving all templates into a new directory or renderer was rejected as a big-bang
  refactor.
- Correcting unrelated Dockerfile, `.gitignore` or dependency behavior was rejected;
  such changes require separate specifications.

## 8. Verification strategy

**Decision**: Implement one task at a time using public AAA RED tests. Unit tests will
cover catalog, metadata and use-case decisions with injected public collaborators.
Integration tests will use `tmp_path` for real path conflicts, partial retries,
preservation and metadata. CLI and end-to-end tests will invoke the registered Typer
application through `CliRunner` for help, eager listing, default equivalence,
unknown identifiers and user-facing messages.

**Rationale**: These levels separate pure policy from filesystem behavior and the
public command contract. They also allow legacy command tests to be replaced
incrementally instead of asserting command-to-command calls or private helpers.

**Alternatives considered**:

- Testing eager callbacks or private file helpers directly was rejected because it
  couples tests to implementation details.
- Mocking the entire filesystem in integration tests was rejected because it cannot
  prove conflict and byte-preservation behavior.

## 9. Scope boundaries

**Decision**: This feature does not add an HTTP profile endpoint, interactive
selection, custom templates, remote discovery, plugins, automatic migrations,
rollback, same-target concurrency control or multiple initial profiles.

**Rationale**: None is required to deliver a safe first profile. The concrete catalog
and metadata version provide clear seams for later requirements without committing
to speculative infrastructure.
