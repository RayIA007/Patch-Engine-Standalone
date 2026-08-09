# Separation Audit

## Decision

The standalone project is created by **copying**, not moving, the Patch Engine implementation. UAAF remains the source repository of the original copy and does not need any Patch Engine deletion for this extraction.

## Included in the standalone runtime

The runtime requires these six modules:

```text
patch_engine/__init__.py
patch_engine/engine.py
patch_engine/exceptions.py
patch_engine/models.py
patch_engine/operations.py
patch_engine/version.py
```

The modules use Python standard-library imports plus relative imports inside `patch_engine`; no `uaaf_core` import is required by the copied runtime.

## Included as validation

The original functional suite is copied and adapted to the standalone import path:

```text
tests/patch_engine_functional_test.py
```

It uses temporary directories and validates six functional scenarios covering all official operations plus backups, Python validation, rollback/failure behavior, overwrite protection, missing targets, and invalid-plan rejection.

## Not copied into the standalone runtime

### `create_patch_engine_structure.py`

This is a UAAF maintenance/bootstrap script that created the original UAAF directory layout under `08_SCRIPTS`. It is not required once the standalone project structure already exists.

### `patch_engine_first_real_patch.py`

This is a UAAF-specific readiness demonstration whose target is `11_LOGS/PATCH_ENGINE_READY.txt` inside the UAAF repository. Its useful concept is represented by standalone examples, but the UAAF-specific script is not part of the new runtime.

### Other `08_SCRIPTS/maintenance/patch_*.py` files

Those scripts patch UAAF components such as runtime pipeline, plugin manager, audit result contracts, documentation auditor, and architecture components. They are UAAF construction/history artifacts, not Patch Engine runtime dependencies.

## Historical architecture document

`PATCH_ENGINE_ARCHITECTURE_V1.md` was used as an architectural reference, but it is not copied unchanged as the standalone canonical document because:

1. it identifies the component as part of the UAAF ecosystem;
2. it carries document version `1.0.0` with status `DRAFT`;
3. the extracted runtime originally reported `0.1.0-alpha`, normalized during standalone packaging completion to PEP 440 version `0.1.0a0`;
4. some architectural language such as absolute atomicity/reversibility must be qualified against the implemented backup-and-best-effort-rollback behavior.

The standalone `docs/architecture.md` therefore documents the implementation that actually exists.

## Runtime adaptations in the standalone copy

No algorithmic behavior was changed. The copied runtime adaptations are limited to branding:

- module docstrings: `UAAF Patch Engine` → `Patch Engine`;
- `PATCH_ENGINE_NAME`: `UAAF Patch Engine` → `Patch Engine`.

The functional test received import-path and wording adaptations required by the new directory layout.

## Validation performed during extraction

The generated standalone copy was validated with:

```text
Functional suite: 6 passed, 0 failed
Python compileall: passed
basic_text_patch.py: success
create_file_patch.py: success
python_method_patch.py: success
```

These checks were run against the standalone copy in an isolated generation environment. A final validation on the target Windows/Python environment should still be performed before publishing a standalone release.
