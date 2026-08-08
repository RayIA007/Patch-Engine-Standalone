# Changelog

## 0.1.0-alpha — Standalone extraction baseline

- Copied the six Patch Engine runtime modules from UAAF commit `be28c354788a152ed76c333ac6de3e7fa2e899a1`.
- Preserved runtime behavior.
- Removed UAAF branding from copied module docstrings and changed `PATCH_ENGINE_NAME` from `UAAF Patch Engine` to `Patch Engine` in the standalone copy only.
- Adapted the inherited functional test import path from `uaaf_tools.patch_engine` to `patch_engine`.
- Added standalone public documentation and practical examples.
- Did not delete, move, or modify the Patch Engine implementation inside UAAF.
