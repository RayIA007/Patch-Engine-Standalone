# Architecture

## Purpose

Patch Engine applies explicitly defined file changes. It does not determine what a project needs; it executes a caller-provided `PatchPlan`.

## Runtime modules

```text
patch_engine/
├── models.py       # immutable plan/result data structures and enums
├── exceptions.py   # Patch Engine exception hierarchy
├── operations.py   # six registered in-memory operations
├── engine.py       # orchestration, backup, validation, write, rollback
├── version.py      # version/name constants
└── __init__.py     # public API exports
```

The runtime modules depend only on the Python standard library and on relative imports within the package.

## Data flow

```text
PatchPlan
   │
   ▼
PatchEngine.execute()
   │
   ├─ validate plan
   ├─ load target file states
   ├─ create backups when enabled
   ├─ dispatch operations in declared order
   ├─ validate changed Python source when enabled
   ├─ write changed files
   └─ build PatchResult

On failure:
   └─ attempt rollback → build failed PatchResult
```

## Primary models

`PatchOperation` describes one requested modification: identifier, operation type, target `Path`, parameter mapping, description, and whether the operation is required.

`PatchPlan` is an ordered collection of operations plus `create_backups` and `validate_python` switches. Both switches default to `True`.

`PatchResult` reports the patch ID/version, final status, per-operation results, per-file changes, summary counts, message, and optional error.

## Validation model

For every plan, the engine validates the `PatchPlan` type, string/non-empty IDs, names and versions, boolean safety switches, a concrete operation sequence, unique string operation IDs, official operation enums, `Path` targets, parameter mappings, and boolean `required` flags.

For changed `.py` files when `validate_python=True`, the engine first runs `ast.parse` on the in-memory content and then compiles a temporary file with `py_compile` before writing the target.

## Backup and rollback model

For existing files and `create_backups=True`, the engine creates a sibling file with the original suffix plus `.bak`, for example `module.py.bak`. Before copying backups, it rejects any generated backup path that is itself another target in the same Patch Plan.

Rollback is attempted when execution fails. Existing files are restored from their backups; files created by the Patch Plan are removed when rollback reaches them. A restore failure for one file is recorded while rollback continues attempting the remaining changed file states.

This is best-effort rollback, not OS-level filesystem transactionality. In particular, disabling backups removes the engine's ability to restore an existing file from a backup if a later failure occurs.

## Public API

The package root exports `PatchEngine`, all plan/result models, operation infrastructure, six concrete operations, the exception hierarchy, and version information. External callers normally need only `PatchEngine`, `PatchPlan`, `PatchOperation`, and `PatchOperationType`.
