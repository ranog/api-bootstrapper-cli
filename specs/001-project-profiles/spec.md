# Feature Specification: Project Profiles

**Feature Branch**: Not created (Git extension is not installed)

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Introduce a versioned project profile contract, preserve the current init behavior as the default fastapi-postgres-api profile, allow explicit profile selection and listing, and fail safely for invalid profiles."

## Clarifications

### Session 2026-12-13

- Q: Quando uma inicialização com profile válido falhar depois de já criar alguns artefatos, qual comportamento devemos garantir? → A: Preservar artefatos criados com segurança, informar a falha e permitir retomada idempotente.
- Q: O que deve acontecer quando `--list-profiles` for usado junto com opções de inicialização? → A: A listagem prevalece, ignora opções de inicialização e termina sem efeitos colaterais.
- Q: Quando um projeto for gerado, ele deve registrar qual profile e versão foram usados? → A: Registrar identificador e versão, detectar diferenças futuras e nunca migrar automaticamente.
- Q: Qual regra de versionamento deve ser usada pelos profiles? → A: Versionamento semântico `MAJOR.MINOR.PATCH`.
- Q: Depois de exibir o resumo do profile, o comando `init` deve aguardar confirmação? → A: Exibir o resumo e continuar automaticamente.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Initialize with a project profile (Priority: P1)

As a backend developer, I want to initialize a project using a named profile so
that I receive a complete, consistent starting point for a known backend scenario.

**Why this priority**: Profile selection is the core product capability. The first
profile must deliver value without breaking the existing initialization flow.

**Independent Test**: Initialize two empty target directories with the same inputs,
one without a profile selection and one with `fastapi-postgres-api`; both must
produce equivalent project capabilities and complete successfully.

**Acceptance Scenarios**:

1. **Given** an empty target directory, **When** the developer initializes without
   selecting a profile, **Then** the default `fastapi-postgres-api` profile is used.
2. **Given** an empty target directory, **When** the developer initializes with the
   `fastapi-postgres-api` profile, **Then** a runnable API project with local database,
   container, quality and test foundations is generated.
3. **Given** either supported environment manager, **When** the developer uses the
   default profile, **Then** the selected environment manager remains respected.
4. **Given** a project created by the current `init` behavior, **When** the profile
   feature is introduced, **Then** existing command usage remains valid and produces
   the same user-visible capabilities.
5. **Given** successful initialization with a profile, **When** the developer inspects
   the project, **Then** the profile identifier and exact version used are available
   as project metadata.
6. **Given** a valid initialization request, **When** the selected profile summary is
   displayed, **Then** initialization continues without requiring interactive
   confirmation.

---

### User Story 2 - Discover available profiles (Priority: P2)

As a developer evaluating the tool, I want to list the available profiles and their
purposes so that I can choose a suitable starting point before creating files.

**Why this priority**: A named profile is only useful when its intent and scope are
discoverable without reading source code.

**Independent Test**: Request the profile list without providing initialization
inputs; the command must display the available identifier, version and summary and
must not create or modify project files.

**Acceptance Scenarios**:

1. **Given** the installed CLI, **When** the developer requests `--list-profiles`,
   **Then** every available profile is displayed with a stable identifier, version
   and concise purpose.
2. **Given** a target directory with existing content, **When** profiles are listed,
   **Then** no target content is created, changed or removed.
3. **Given** the initial release of this feature, **When** profiles are listed,
   **Then** `fastapi-postgres-api` is identified as the default.
4. **Given** profile listing together with initialization-only options, **When** the
   command runs, **Then** all profiles are listed, initialization options are ignored
   and the command exits successfully without modifying a target.

---

### User Story 3 - Reject unsafe profile execution (Priority: P3)

As a developer, I want invalid profile selections and file conflicts to be handled
before destructive work so that a typo or repeated execution does not damage my
project.

**Why this priority**: Profiles coordinate many generated artifacts; predictable
failure and idempotency are required for trust in the feature.

**Independent Test**: Attempt initialization with an unknown profile and repeat a
valid initialization over existing files; the unknown selection must fail without
creating files, while the repeat must preserve existing content.

**Acceptance Scenarios**:

1. **Given** an unknown profile identifier, **When** initialization is requested,
   **Then** the operation fails before modifying the target and reports the valid
   identifiers.
2. **Given** an installed catalog containing an invalid profile definition or an
   unresolved default, **When** the catalog is constructed before initialization,
   **Then** validation fails before target IO and does not silently fall back to
   another profile.
3. **Given** files previously generated by the selected profile, **When** the same
   initialization is repeated, **Then** existing content is preserved and missing
   artifacts can be created safely.
4. **Given** an existing user-owned file at a generated path, **When** initialization
   runs, **Then** the file is not overwritten without explicit user intent.
5. **Given** a valid profile that fails after creating some artifacts, **When** the
   developer corrects the reported cause and repeats initialization, **Then** safe
   artifacts are preserved and the operation resumes by creating what is missing.
6. **Given** a project generated with an older version of a profile, **When** a newer
   CLI initializes the same target, **Then** the version difference is reported and
   no automatic migration or overwrite occurs.

### Edge Cases

- The profile identifier differs only by letter case or surrounding whitespace.
- Profile listing is requested together with initialization options; listing takes
  precedence and remains side-effect free.
- The target directory does not exist yet.
- The target contains only some of the artifacts expected by the profile.
- A generated directory exists where the profile expects to create a file, or a
  file exists where it expects a directory.
- Initialization fails after some safe artifacts are generated; completed artifacts
  remain intact, the failed step is reported and a repeated run can resume.
- The installed profile version differs from the version recorded in an existing
  project; the difference is reported without automatic migration.
- The selected environment manager is unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST maintain a catalog of available project profiles.
- **FR-002**: Every profile MUST expose a stable identifier, a profile version, a
  concise purpose and a summary of the capabilities it provides.
- **FR-003**: The initial catalog MUST contain `fastapi-postgres-api` and identify it
  as the default profile.
- **FR-004**: Initializing without a profile selection MUST remain behaviorally
  compatible with the existing `init` command by selecting the default profile.
- **FR-005**: Developers MUST be able to select a profile explicitly with
  `--profile`.
- **FR-006**: Developers MUST be able to request `--list-profiles` without supplying
  inputs required only for project creation.
- **FR-007**: Listing profiles MUST be a terminal, side-effect-free action that
  identifies the default profile and is not altered by initialization-only options.
- **FR-008**: Before project changes begin, initialization MUST display the selected
  profile and a concise summary of what it will provide, then continue without
  requiring interactive confirmation.
- **FR-009**: The `fastapi-postgres-api` profile MUST preserve the current generated
  project capabilities: a FastAPI application exercised by the generated health and
  CRUD tests; a local PostgreSQL service declared in Docker Compose; the Alembic
  dependency as the database migration foundation; container configuration;
  environment example; development commands; quality hooks; and automated test
  structure. Creating `alembic.ini` and the `alembic/` directory remains the
  responsibility of the existing `add-alembic` command.
- **FR-010**: Profile selection MUST work with every environment manager supported
  by the existing `init` command.
- **FR-011**: An unknown profile identifier MUST be rejected before target files are
  changed and the error MUST include the available identifiers.
- **FR-012**: An unknown explicitly selected profile or a catalog definition missing
  required metadata, scaffold, valid version, valid manifest or resolvable default
  MUST fail before target IO and MUST NOT trigger an automatic fallback.
- **FR-013**: Repeating initialization MUST preserve byte-for-byte existing
  user-owned content and profile paths declared `CREATE_ONLY`. Paths explicitly
  declared `MERGE` MAY receive only idempotent updates to owned fields or additive
  entries while preserving unrelated content. Paths delegated to existing external
  tool collaborators MAY change only according to their existing contracts.
- **FR-014**: A repeated initialization MAY create artifacts that are still missing
  when doing so does not overwrite existing content.
- **FR-015**: Existing top-level commands, grouped command aliases and environment
  manager choices MUST remain available.
- **FR-016**: Completion and failure messages MUST identify the selected profile and
  provide an actionable next step.
- **FR-017**: When a valid profile fails after changes begin, the system MUST
  preserve safely created artifacts, identify the failed step and support an
  idempotent retry; it MUST NOT promise rollback of external side effects.
- **FR-018**: A successfully generated project MUST record the stable identifier and
  exact version of the profile used as non-secret project metadata.
- **FR-019**: When the installed profile version differs from project metadata, the
  system MUST report the difference and MUST NOT automatically migrate or overwrite
  existing project content.
- **FR-020**: Profile versions MUST follow `MAJOR.MINOR.PATCH`: MAJOR identifies an
  incompatible contract change, MINOR an additive compatible capability and PATCH
  a compatible correction.

### Key Entities

- **Project Profile**: A named and versioned description of a project starting point,
  including its purpose, provided capabilities, required inputs and validation rules.
- **Profile Catalog**: The set of project profiles available in the installed CLI,
  including which profile is the default.
- **Initialization Request**: The developer's target, Python version, environment
  manager, dependency-installation choice and optional profile selection.
- **Initialization Outcome**: The selected profile, created or preserved artifacts,
  recorded profile metadata, completion status and actionable messages returned to
  the developer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For equivalent empty targets and inputs, initialization with no profile
  and initialization with the explicit default produce the same observable project
  capabilities in 100% of acceptance runs.
- **SC-002**: Developers can discover every available profile, its version, purpose
  and default status with one side-effect-free command.
- **SC-003**: Unknown profile selections are rejected before any target artifact is
  created or changed in 100% of acceptance runs.
- **SC-004**: In 100% of idempotency scenarios, repeating initialization preserves
  byte-for-byte all existing user-owned and `CREATE_ONLY` profile content; declared
  `MERGE` paths preserve unrelated content and external-tool paths remain governed by
  their existing collaborator contracts.
- **SC-005**: The compatibility matrix of `pyenv` and `uv`, install and no-install,
  explicit and default target path, and implicit and explicit default profile
  continues to provide the same user-visible capabilities. Existing top-level and
  grouped command aliases remain registered.
- **SC-006**: After initializing with dependency installation, the generated test
  suite executes the health and CRUD flows without adding scaffold files, the
  declared local database service is discoverable, and the migration dependency is
  available without automatically creating its opt-in configuration.
- **SC-007**: Every successfully generated project exposes the exact profile
  identifier and version used, and a later version difference is reported without
  changing existing content.

## Assumptions

- The current `init` output is the compatibility baseline for the default profile.
- `fastapi-postgres-api` is a more accurate initial identifier than a name claiming
  a specific internal architecture.
- Profiles included in this feature are bundled with the CLI and do not require
  network access to discover or select.
- Profile versions describe the profile contract independently from the CLI package
  version.
- Profile identifiers are treated as exact public identifiers; invalid spelling or
  casing produces an actionable error instead of selecting a near match.
- Interactive selection, custom profiles, remote catalogs, template overrides,
  plugins, multiple initial profiles, HTTP profile endpoints and migration of
  existing non-generated projects are outside this feature.
