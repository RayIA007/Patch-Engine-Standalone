# Packaging

Patch Engine is configured as an installable Python distribution through `pyproject.toml` using the `setuptools.build_meta` backend.

## Distribution identity

- Distribution name: `patch-engine-standalone`
- Import package: `patch_engine`
- Runtime/distribution version: `0.1.0a0`
- Supported Python baseline: `>=3.14`
- Runtime dependencies: none outside the Python standard library

The version is single-sourced from `patch_engine.version.__version__`. The original extraction used the human-readable label `0.1.0-alpha`; packaging completion normalizes that same alpha stage to the PEP 440 canonical form `0.1.0a0`.

## Build

Install the standard build frontend and create both the wheel and source distribution:

```powershell
python -m pip install build
python -m build
```

Expected artifacts are created under `dist/`:

```text
patch_engine_standalone-0.1.0a0-py3-none-any.whl
patch_engine_standalone-0.1.0a0.tar.gz
```

`dist/`, `build/`, virtual environments, and generated `*.egg-info/` directories are ignored by Git.

`SHA256SUMS.txt` is a repository-tree integrity manifest and is intentionally not included in the source distribution; wheel and sdist artifacts have their own hashes when built.

## Clean installation validation

The CI workflow builds both distribution formats. It then installs the wheel and source distribution into separate clean virtual environments and validates:

- `import patch_engine` succeeds outside the repository working directory;
- the installed distribution metadata reports `patch-engine-standalone` version `0.1.0a0`;
- the installed runtime reports the same version;
- the public engine API is importable.

This confirms that the project works as an installed package rather than only from a source checkout.

## Publication status

Packaging readiness does **not** publish Patch Engine to PyPI. There is no upload or release job in CI.

A software license has intentionally not been selected in this project, so `pyproject.toml` does not claim a license. Choose and document a license before any public package-index publication or redistribution workflow that requires explicit licensing terms.
