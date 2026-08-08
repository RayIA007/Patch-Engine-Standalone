# Usage

## 1. Import the public API

```python
from pathlib import Path
from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan
```

## 2. Describe operations

```python
operation = PatchOperation(
    operation_id="replace-title",
    operation_type=PatchOperationType.REPLACE_TEXT,
    target_file=Path("README.md"),
    parameters={
        "old_text": "# Old Title",
        "new_text": "# New Title",
    },
)
```

`operation_id` must be unique inside the plan. The target must be a `pathlib.Path`.

## 3. Build a PatchPlan

```python
plan = PatchPlan(
    patch_id="docs-title-001",
    name="Update README title",
    version="1.0.0",
    description="Replace the exact README heading.",
    operations=[operation],
    create_backups=True,
    validate_python=True,
)
```

Backups and Python validation default to `True`, so they can usually be omitted.

## 4. Execute

```python
result = PatchEngine().execute(plan)
```

The engine returns a `PatchResult`; expected operational failures are represented in that result instead of requiring the caller to catch every Patch Engine exception.

## 5. Inspect the result

```python
print(result.status.value)
print(result.message)
print(result.error)
print(result.summary.changed_files)

for change in result.file_changes:
    print(change.target_file, change.changed, change.backup_file)
```

## Required vs optional operations

`PatchOperation.required` defaults to `True`. If a required operation fails, the plan fails. A non-required operation can report failure while execution continues to later operations; inspect every `OperationResult` if you use optional operations.

## Target-file behavior

Operations other than `WRITE_FILE` require the target file to exist. `WRITE_FILE` can create a missing target and creates parent directories during the write stage.
