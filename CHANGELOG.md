# Changelog

## 0.1.0a0 — 2026-08-08 — Standalone packaging-ready alpha

- Added standards-based `pyproject.toml` metadata using the `setuptools.build_meta` backend.
- Added `MANIFEST.in` so public documentation, examples, tests, and changelog are present in source distributions.
- Added packaging metadata tests and clean-install CI validation for both wheel and source-distribution artifacts.
- Declared the supported Python baseline as `>=3.14` and retained zero external runtime dependencies.
- Single-sourced distribution version metadata from `patch_engine.version.__version__`.
- Normalized the original `0.1.0-alpha` extraction label to the PEP 440 canonical alpha version `0.1.0a0`; this does not represent a stable 1.0 release.
- Documented that the project is not published to PyPI and intentionally does not claim a software license until one is explicitly selected.
- Expanded the unit suite from 63 to 135 tests before packaging tests, while retaining the 6 inherited functional tests.
- Added focused coverage for backups, rollback, filesystem failures, UTF-8 errors, plan validation, operation edge cases, and advanced multi-operation flows.
- Fixed `WRITE_FILE` so a missing target can be created with empty content.
- Classified UTF-8 decode and encode failures as structured Patch Engine file errors instead of unexpected engine failures.
- Rejected backup paths that collide with another target in the same Patch Plan before any backup copy occurs.
- Hardened best-effort rollback so a failure restoring one file does not prevent attempts to restore later changed files; rollback errors are aggregated.
- Hardened Patch Plan validation for metadata types, boolean safety flags, operation sequences, operation IDs/types, parameter mappings, and the `required` flag.

## 0.1.0-alpha — Standalone extraction baseline

- Copied the six Patch Engine runtime modules from UAAF commit `be28c354788a152ed76c333ac6de3e7fa2e899a1`.
- Preserved runtime behavior.
- Removed UAAF branding from copied module docstrings and changed `PATCH_ENGINE_NAME` from `UAAF Patch Engine` to `Patch Engine` in the standalone copy only.
- Adapted the inherited functional test import path from `uaaf_tools.patch_engine` to `patch_engine`.
- Added standalone public documentation and practical examples.
- Did not delete, move, or modify the Patch Engine implementation inside UAAF.
