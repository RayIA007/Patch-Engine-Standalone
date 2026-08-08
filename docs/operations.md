# Operations

Patch Engine recognizes six operation types. Operation parameters are supplied through `PatchOperation.parameters`.

## ReplaceText

Type: `PatchOperationType.REPLACE_TEXT`

Parameters:

- `old_text` — required non-empty string.
- `new_text` — required string; may be empty.

Behavior: requires exactly one `old_text` match. If the old text is absent but the requested new text already exists, the operation reports an already-applied conflict instead of duplicating the change.

## InsertBefore

Type: `PatchOperationType.INSERT_BEFORE`

Parameters:

- `anchor` — required non-empty string.
- `content` — required string; may be empty.

Behavior: inserts content before exactly one anchor. If the combined inserted-content-plus-anchor already exists, it returns success with no change.

## InsertAfter

Type: `PatchOperationType.INSERT_AFTER`

Parameters:

- `anchor` — required non-empty string.
- `content` — required string; may be empty.

Behavior: inserts content after exactly one anchor. If the combined anchor-plus-inserted-content already exists, it returns success with no change.

## ReplaceMethodBody

Type: `PatchOperationType.REPLACE_METHOD_BODY`

Parameters:

- `method_name` — required non-empty string.
- `new_body` — required non-empty Python body text.
- `class_name` — optional string. Omit it for a module-level function.

Behavior: parses Python source with `ast`, locates exactly one function/method, uses AST line positions to replace its body, and preserves the file's detected newline convention. It does not perform semantic refactoring.

## EnsureImport

Type: `PatchOperationType.ENSURE_IMPORT`

Parameters:

- `import_statement` — required string containing exactly one valid Python `import` or `from ... import ...` statement.

Behavior: if the exact stripped import line already exists, no change is made. Otherwise the source is parsed and the import is inserted after a module docstring and `__future__` imports when present.

## WriteFile

Type: `PatchOperationType.WRITE_FILE`

Parameters:

- `content` — required string; may be empty.
- `overwrite` — optional boolean, default `False`.

Behavior: creates a missing file. For an existing file, overwrite is refused unless `overwrite=True`, except when its current content already equals the requested content, which is treated as a no-change success.
