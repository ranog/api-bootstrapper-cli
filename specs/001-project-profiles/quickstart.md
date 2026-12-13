# Phase 1 Quickstart: Project Profiles

This guide defines the acceptance path for the planned feature. Run it after the
implementation tasks are complete.

## Prerequisites

- Python 3.12 or 3.13
- the repository development environment installed
- the selected environment manager (`pyenv`/Poetry or `uv`) available for creation
  scenarios
- repository gates green before and after the acceptance run

```bash
source .venv/bin/activate
make check
make test
```

## 1. Discover profiles without side effects

```bash
api-bootstrapper init --list-profiles
```

Expected:

- exit code `0`;
- `fastapi-postgres-api`, version `1.0.0`, purpose and capabilities are shown;
- it is marked as the default;
- no `--python` value is requested;
- no project file or external command is created or executed.

Listing remains terminal even with creation options:

```bash
api-bootstrapper init \
  --list-profiles \
  --python ignored \
  --path /path/that/must/not/be/created \
  --profile unknown-profile \
  --manager unknown-manager
```

Expected: the same successful complete listing and no target mutation.

## 2. Compare implicit and explicit defaults

```bash
PROFILE_ACCEPTANCE_ROOT="$(mktemp -d)"

api-bootstrapper init \
  --python 3.12.12 \
  --manager uv \
  --path "$PROFILE_ACCEPTANCE_ROOT/implicit"

api-bootstrapper init \
  --python 3.12.12 \
  --manager uv \
  --profile fastapi-postgres-api \
  --path "$PROFILE_ACCEPTANCE_ROOT/explicit"
```

Expected:

- both commands identify `fastapi-postgres-api` version `1.0.0` before changes;
- both complete without a confirmation prompt;
- both provide equivalent runnable API, PostgreSQL, container, environment,
  development, quality and test capabilities;
- both contain `.api-bootstrapper.json` matching the published schema.

Inspect the completion marker:

```bash
sed -n '1,40p' "$PROFILE_ACCEPTANCE_ROOT/implicit/.api-bootstrapper.json"
```

Expected profile payload:

```json
{
  "schema_version": 1,
  "profile": {
    "identifier": "fastapi-postgres-api",
    "version": "1.0.0"
  }
}
```

## 3. Validate compatibility and runnable capabilities

The automated acceptance matrix covers the full cross-product below:

| Dimension | Values |
|---|---|
| Environment manager | `pyenv`, `uv` |
| Dependency installation | install, no-install |
| Target | explicit `--path`, default current directory |
| Profile selection | implicit default, explicit `fastapi-postgres-api` |

Run the public command and filesystem acceptance modules:

```bash
poetry run pytest \
  tests/unit/commands/test_init.py \
  tests/integration/test_project_profile_generation.py
```

Use the installed-dependency `uv` project from the preceding step to prove the
generated capabilities:

```bash
(
  cd "$PROFILE_ACCEPTANCE_ROOT/implicit"
  uv run pytest
  uv run alembic --help
  docker compose config --services | grep -Fx db
  test ! -e alembic.ini
  test ! -d alembic
)
```

Expected:

- generated health and CRUD tests pass without adding scaffold files;
- Docker Compose declares the local `db` service;
- Alembic is installed as the migration foundation;
- migration configuration is not created automatically and remains owned by
  `api-bootstrapper add-alembic`.

## 4. Reject an unknown profile before mutation

```bash
api-bootstrapper init \
  --python 3.12.12 \
  --profile FastAPI-Postgres-API \
  --path "$PROFILE_ACCEPTANCE_ROOT/invalid"
```

Expected:

- non-zero exit;
- the received identifier and `fastapi-postgres-api` are shown;
- `$PROFILE_ACCEPTANCE_ROOT/invalid` is not created or changed;
- no fallback profile or external command runs.

Repeat with leading/trailing whitespace to confirm exact matching.

## 5. Prove idempotent retry and preservation

After the successful implicit run, add user content to a generated file and remove a
safe generated artifact:

```bash
printf '\n# user-owned change\n' >> "$PROFILE_ACCEPTANCE_ROOT/implicit/Makefile"
cp "$PROFILE_ACCEPTANCE_ROOT/implicit/Makefile" \
  "$PROFILE_ACCEPTANCE_ROOT/makefile-before-retry"
printf 'custom-entry\n' > "$PROFILE_ACCEPTANCE_ROOT/implicit/.gitignore"
printf 'USER_VALUE=keep\n' > "$PROFILE_ACCEPTANCE_ROOT/implicit/.env.local"
cp "$PROFILE_ACCEPTANCE_ROOT/implicit/.env.local" \
  "$PROFILE_ACCEPTANCE_ROOT/env-local-before-retry"
rm "$PROFILE_ACCEPTANCE_ROOT/implicit/Dockerfile"

api-bootstrapper init \
  --python 3.12.12 \
  --manager uv \
  --no-install \
  --path "$PROFILE_ACCEPTANCE_ROOT/implicit"

cmp "$PROFILE_ACCEPTANCE_ROOT/makefile-before-retry" \
  "$PROFILE_ACCEPTANCE_ROOT/implicit/Makefile"
cmp "$PROFILE_ACCEPTANCE_ROOT/env-local-before-retry" \
  "$PROFILE_ACCEPTANCE_ROOT/implicit/.env.local"
grep -Fx 'custom-entry' "$PROFILE_ACCEPTANCE_ROOT/implicit/.gitignore"
grep -Fx '.vscode/' "$PROFILE_ACCEPTANCE_ROOT/implicit/.gitignore"
grep -Fx '.idea/' "$PROFILE_ACCEPTANCE_ROOT/implicit/.gitignore"
test -f "$PROFILE_ACCEPTANCE_ROOT/implicit/Dockerfile"
```

Expected: the changed Makefile is byte-for-byte preserved, the missing Dockerfile is
recreated, `.env.local` remains untouched, `.gitignore` receives only its declared
additive entries while preserving `custom-entry`, metadata still records the exact
same profile version, and the retry completes.

## 6. Reject a structural conflict before generation

```bash
mkdir "$PROFILE_ACCEPTANCE_ROOT/conflict"
printf 'not a directory\n' > "$PROFILE_ACCEPTANCE_ROOT/conflict/src"

api-bootstrapper init \
  --python 3.12.12 \
  --profile fastapi-postgres-api \
  --path "$PROFILE_ACCEPTANCE_ROOT/conflict"
```

Expected: non-zero exit naming `src`, the expected directory kind and a corrective
action. No other profile artifact is created.

The automated integration suite must also cover a directory where a file is expected
and a symlink at a managed path.

## 7. Reject profile-version mismatch without migration

In an isolated acceptance project, change only the recorded profile version to an
older value and rerun the same command:

```bash
sed -i.bak 's/"version": "1.0.0"/"version": "0.9.0"/' \
  "$PROFILE_ACCEPTANCE_ROOT/explicit/.api-bootstrapper.json"

api-bootstrapper init \
  --python 3.12.12 \
  --manager uv \
  --no-install \
  --path "$PROFILE_ACCEPTANCE_ROOT/explicit"
```

Expected: non-zero exit reporting recorded `0.9.0` and installed `1.0.0`, no
automatic migration and no other project content change.

## 8. Run final gates

```bash
make format
make test
make check
make validate-skills
make build
```

The acceptance evidence is local filesystem and CLI behavior. It does not prove
availability of remote package indexes, container registries or every external tool
version outside the tested environment.
