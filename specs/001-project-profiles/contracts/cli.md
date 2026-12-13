# CLI Contract: Project Profiles

## Initialize a project

```text
api-bootstrapper init --python VERSION [OPTIONS]
```

Existing options retain their meanings and aliases. This feature adds:

| Option | Required | Default | Behavior |
|---|---|---|---|
| `--profile IDENTIFIER` | No | `fastapi-postgres-api` | Selects one exact installed profile |
| `--list-profiles` | No | false | Lists installed profiles and exits without initialization |

`--python` remains required for initialization. `--path`, `--install/--no-install`
and `--manager` retain their existing public contracts.

Before changing the target, the command prints:

- selected profile identifier and exact version;
- concise purpose and capabilities;
- no confirmation prompt.

On success, the command prints the selected identifier/version, metadata path and
actionable next steps. Exit code is `0`.

## List profiles

```text
api-bootstrapper init --list-profiles
```

The listing contains every installed profile in deterministic order with:

- exact identifier;
- exact version;
- concise purpose;
- capability summary;
- an explicit default marker.

Listing is eager and terminal. It does not require `--python`, read or write the
target, execute shell tools, access the network or create project metadata. When it
appears with `--python`, `--path`, `--manager`, `--profile`, installation flags or
invalid initialization-only values, listing takes precedence, those values are not
used for initialization, and the command exits `0` after the same complete listing.

Help and shell completion remain side-effect free.

## Errors

| Condition | Exit code | Required observable message | Target effect |
|---|---:|---|---|
| Missing `--python` during initialization | `2` | Existing Click missing-option diagnostic | None |
| Unknown, case-mismatched or whitespace-altered profile | `1` | Received value and all valid identifiers | None |
| Invalid installed catalog or profile definition | `1` | Missing or invalid metadata, scaffold, manifest or default and corrective action | None |
| Invalid or unsupported metadata | `1` | Metadata path and repair guidance | None |
| Different recorded identifier or version | `1` | Recorded and installed values; no automatic migration | None |
| Predictable file/directory/symlink conflict | `1` | Conflicting path, expected kind and corrective action | None |
| Failure after changes begin | `1` | Profile, failed step and retry guidance | Safe completed artifacts remain |

An explicit invalid profile never falls back to the default. Inputs are not trimmed
or case-normalized.

## Backward compatibility

- Invocations that already provide `--python` continue to parse and select
  `fastapi-postgres-api` when `--profile` is omitted.
- Existing top-level commands and grouped aliases remain registered.
- Both existing environment-manager choices remain supported.
- The generated project retains the current runnable API, PostgreSQL, migrations,
  container, environment, development, quality and test capabilities.
- Migration foundation means the Alembic dependency is available; migration files
  remain opt-in through `add-alembic`.
- This feature adds no HTTP endpoint and changes no existing API route.

The compatibility matrix covers both managers, install and no-install, explicit and
default target paths, and implicit and explicit selection of the default profile.

## Preservation contract

- Existing user-owned and `CREATE_ONLY` profile content is byte-preserved.
- Declared `MERGE` paths may update only owned fields or add idempotent entries while
  preserving unrelated content.
- `REUSE` paths remain governed by their existing external-tool collaborator.
- `.env.local` and `.env.testing` are never managed by the profile.
