# Development

## Design constraint

Keep Patch Engine focused on explicit file modifications. Do not add audit logic, architectural decision-making, AI interpretation, dependency management, or unrelated project orchestration to the runtime package.

## Source layout

The runtime is intentionally small: six modules under `patch_engine/`.

- `models.py` owns data contracts.
- `exceptions.py` owns domain exceptions.
- `operations.py` owns registered in-memory operations.
- `engine.py` owns execution orchestration and filesystem commit/rollback behavior.
- `version.py` owns version/name constants.
- `__init__.py` owns the public API surface.

## Automated validation

Run the unit suite:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Then run the inherited functional suite:

```powershell
python tests/patch_engine_functional_test.py
```

The suites use isolated temporary directories for filesystem scenarios, so they do not patch repository source files during normal execution.

## Validation before a release

At minimum:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python tests/patch_engine_functional_test.py
python -m compileall -q patch_engine tests examples
```

Then run each example and confirm it exits successfully.

## Packaging validation

The repository is an installable Python distribution configured by `pyproject.toml`. Packaging changes must preserve the separation between the distribution name `patch-engine-standalone` and the import package `patch_engine`.

Before treating a packaging change as complete, build both distribution formats and validate clean installation:

```powershell
python -m pip install build
python -m build
```

GitHub CI performs the authoritative clean-environment wheel and source-distribution installation checks on Python 3.14.6. See `docs/packaging.md` for the packaging contract.

## Adding an operation

A new operation would require changes to the operation enum, a concrete handler, the operation registry, tests, public exports if appropriate, and the public documentation. Do not advertise an operation until all of those pieces agree.
