# Practical Examples

Runnable versions are included in `examples/` and operate only inside temporary directories.

## Replace exact text

```python
PatchOperation(
    operation_id="replace-environment",
    operation_type=PatchOperationType.REPLACE_TEXT,
    target_file=Path("config.txt"),
    parameters={"old_text": "environment=dev", "new_text": "environment=test"},
)
```

## Insert content before an anchor

```python
PatchOperation(
    operation_id="insert-note",
    operation_type=PatchOperationType.INSERT_BEFORE,
    target_file=Path("notes.md"),
    parameters={"anchor": "## End", "content": "> Generated note\n\n"},
)
```

## Ensure a Python import

```python
PatchOperation(
    operation_id="ensure-path-import",
    operation_type=PatchOperationType.ENSURE_IMPORT,
    target_file=Path("service.py"),
    parameters={"import_statement": "from pathlib import Path"},
)
```

## Replace one method body

```python
PatchOperation(
    operation_id="normalize-name",
    operation_type=PatchOperationType.REPLACE_METHOD_BODY,
    target_file=Path("service.py"),
    parameters={
        "class_name": "UserService",
        "method_name": "normalize_name",
        "new_body": "return value.strip().title()\n",
    },
)
```

## Create a new file

```python
PatchOperation(
    operation_id="create-marker",
    operation_type=PatchOperationType.WRITE_FILE,
    target_file=Path("generated/READY.txt"),
    parameters={"content": "ready\n", "overwrite": False},
)
```

## Multi-operation plan

Operations are executed in the order declared in `PatchPlan.operations`. Multiple operations targeting the same file share the evolving in-memory content, so later operations see earlier operation results before the final write stage.
