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

## Adding an operation

A new operation would require changes to the operation enum, a concrete handler, the operation registry, tests, public exports if appropriate, and the public documentation. Do not advertise an operation until all of those pieces agree.
