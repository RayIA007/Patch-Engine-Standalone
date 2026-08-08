# Safety, Validation, and Rollback

## Default safety settings

A `PatchPlan` defaults to:

```python
create_backups=True
validate_python=True
```

Keep these defaults unless you have a specific reason to reduce protection.

## Backups

For every existing target file, the engine creates a sibling `.bak` file before applying operations when backups are enabled.

Examples:

```text
settings.json     -> settings.json.bak
module.py         -> module.py.bak
```

A newly created `WRITE_FILE` target has no pre-existing content, so it does not receive an original-file backup. Before backup creation starts, the engine rejects a generated `.bak` path if that path is also another target in the same Patch Plan.

## Python validation

Changed `.py` files can be validated before commit in two stages:

1. `ast.parse` checks syntactic parseability.
2. `py_compile` compiles a temporary copy with `doraise=True`.

This verifies Python syntax/compilability. It does **not** prove business correctness, type correctness, test correctness, or runtime behavior.

## Rollback

When a Patch Engine failure occurs, the engine attempts rollback of changed file states. Existing files are restored from backups; newly created files are removed.

Rollback is best-effort. If one file cannot be restored, that failure is recorded and the engine continues attempting rollback for the remaining changed file states. Any rollback failures are included in the final error text.

### Important limitation

If `create_backups=False`, an existing file has no backup available for restoration. Therefore, do not describe rollback/reversibility as guaranteed when backups are disabled.

## Not a strict atomic filesystem transaction

The engine writes changed files sequentially. Its backup-and-rollback design provides recovery behavior, but it does not use an operating-system transactional filesystem or an all-files atomic commit primitive.

## Safe operating practice

- Keep backups enabled.
- Keep Python validation enabled for Python patches.
- Use exact, narrow targets.
- Review `PatchResult` before assuming success.
- Run project-specific tests after a successful patch.
- Use version control in the project being modified.
