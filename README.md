# Patch Engine

Patch Engine is a small Python component for applying explicit, structured file modifications through `PatchPlan` objects. It was extracted as a standalone copy from the Patch Engine implementation that existed inside UAAF, without removing or changing the UAAF copy.

**Implementation version:** `0.1.0a0`

## What it does

Patch Engine receives an ordered `PatchPlan`, loads the target files, optionally creates `.bak` backups, applies registered in-memory operations, optionally validates changed Python files with `ast.parse` and `py_compile`, writes changed files, and returns a structured `PatchResult`.

The supported operations are:

- `REPLACE_TEXT` — replace one exact text fragment.
- `INSERT_BEFORE` — insert content before one exact anchor.
- `INSERT_AFTER` — insert content after one exact anchor.
- `REPLACE_METHOD_BODY` — replace one Python function or method body using AST source positions.
- `ENSURE_IMPORT` — add one exact Python import if it is not already present.
- `WRITE_FILE` — create a file or replace its complete content when overwrite is explicitly allowed.

## What it does not do

Patch Engine does not decide what should be changed. It does not perform audits, semantic refactoring, AI interpretation, dependency management, database migrations, or package installation. The caller must define the exact `PatchPlan`.

## Requirements

- Python `>=3.14` is the declared and validated baseline.
- Runtime dependencies: Python standard library only.
- Distribution name: `patch-engine-standalone`.
- Import package: `patch_engine`.
- Run commands from the project root.

## Quick start

```python
from pathlib import Path

from patch_engine import (
    PatchEngine,
    PatchOperation,
    PatchOperationType,
    PatchPlan,
)

target = Path("example.txt")
target.write_text("hello world\n", encoding="utf-8")

plan = PatchPlan(
    patch_id="example-001",
    name="Replace greeting",
    version="1.0.0",
    description="Replace one exact fragment.",
    operations=[
        PatchOperation(
            operation_id="replace-greeting",
            operation_type=PatchOperationType.REPLACE_TEXT,
            target_file=target,
            parameters={
                "old_text": "hello world",
                "new_text": "hello Patch Engine",
            },
        )
    ],
)

result = PatchEngine().execute(plan)
print(result.status.value)
print(target.read_text(encoding="utf-8"))
```

By default, existing target files receive a sibling backup such as `example.txt.bak`.

## Safety model

The default `PatchPlan` enables backups and Python validation. For changed `.py` files, Patch Engine parses the modified source with the Python AST and compiles a temporary copy before committing the file. On a Patch Engine failure it attempts rollback. Rollback of an existing file requires a backup, so disabling backups reduces recovery guarantees.

Patch Engine is transaction-like but **not a filesystem-atomic transaction manager**: files are written sequentially and rollback is best-effort. Do not present it as providing OS-level atomic commits.

## Validation

Run the unit suite and the inherited functional suite:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python tests/patch_engine_functional_test.py
```

The unit suite covers operation behavior, plan validation, backups, rollback, filesystem and UTF-8 failures, Python validation, result summaries, and multi-operation integration flows. The inherited functional suite uses isolated temporary directories rather than real project files and provides an additional end-to-end check of the six official operations and core safety behavior.

Packaging metadata and build behavior are also validated. CI builds a wheel and source distribution, installs each into a separate clean virtual environment, and imports Patch Engine from outside the repository directory. See [`docs/packaging.md`](docs/packaging.md).

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — implemented architecture and execution flow.
- [`docs/operations.md`](docs/operations.md) — operation parameters and behavior.
- [`docs/usage.md`](docs/usage.md) — how to build and execute Patch Plans.
- [`docs/safety-and-rollback.md`](docs/safety-and-rollback.md) — backups, validation, rollback, and limitations.
- [`docs/examples.md`](docs/examples.md) — practical examples.
- [`docs/development.md`](docs/development.md) — project layout, tests, and contribution constraints.
- [`docs/packaging.md`](docs/packaging.md) — build metadata, wheel/sdist creation, clean-install validation, and publication status.
- [`docs/provenance.md`](docs/provenance.md) — origin and standalone adaptations.
- [`docs/separation-audit.md`](docs/separation-audit.md) — copy-only separation decisions and exclusions.

## Project layout

```text
Patch-Engine-Standalone/
├── patch_engine/
│   ├── __init__.py
│   ├── engine.py
│   ├── exceptions.py
│   ├── models.py
│   ├── operations.py
│   └── version.py
├── tests/
│   ├── patch_engine_functional_test.py
│   ├── test_engine_unittest.py
│   ├── test_models_api_unittest.py
│   ├── test_operations_unittest.py
│   ├── test_safety_rollback_unittest.py
│   ├── test_filesystem_errors_unittest.py
│   ├── test_operation_edgecases_unittest.py
│   ├── test_plan_validation_unittest.py
│   ├── test_internal_edgepaths_unittest.py
│   ├── test_advanced_integration_unittest.py
│   └── test_packaging_unittest.py
├── examples/
│   ├── basic_text_patch.py
│   ├── create_file_patch.py
│   └── python_method_patch.py
├── docs/
│   ├── architecture.md
│   ├── operations.md
│   ├── usage.md
│   ├── safety-and-rollback.md
│   ├── examples.md
│   ├── development.md
│   ├── packaging.md
│   ├── provenance.md
│   └── separation-audit.md
├── pyproject.toml
├── MANIFEST.in
├── CHANGELOG.md
├── README.md
└── .gitignore
```

## Current status

The standalone project is now packaging-ready as an installable Python distribution while remaining an alpha release. The runtime and distribution version is `0.1.0a0`, the PEP 440 canonical form of the earlier extraction label `0.1.0-alpha`. GitHub CI is configured to validate the runtime, full test baseline, wheel build, source distribution build, and clean installation. The project is not published to PyPI, and no software license has been selected or claimed.
