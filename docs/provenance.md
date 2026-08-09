# Provenance

## Source

This standalone baseline was created from the Patch Engine implementation present in the public UAAF repository at commit:

```text
be28c354788a152ed76c333ac6de3e7fa2e899a1
```

Copied runtime source paths:

```text
08_SCRIPTS/uaaf_tools/patch_engine/__init__.py
08_SCRIPTS/uaaf_tools/patch_engine/engine.py
08_SCRIPTS/uaaf_tools/patch_engine/exceptions.py
08_SCRIPTS/uaaf_tools/patch_engine/models.py
08_SCRIPTS/uaaf_tools/patch_engine/operations.py
08_SCRIPTS/uaaf_tools/patch_engine/version.py
```

Copied/adapted validation source:

```text
08_SCRIPTS/tests/patch_engine_functional_test.py
```

Historical architecture reference used during the audit:

```text
08_SCRIPTS/architecture/PATCH_ENGINE_ARCHITECTURE_V1.md
```

## Standalone adaptations

Only the standalone copy was changed:

1. Runtime module branding text changed from `UAAF Patch Engine` to `Patch Engine`.
2. `PATCH_ENGINE_NAME` changed to `Patch Engine`.
3. Functional-test imports changed from `uaaf_tools.patch_engine` to `patch_engine` and UAAF-specific runner wording was removed.
4. New standalone documentation and temporary-directory examples were added.

No source file was removed from or modified inside UAAF as part of producing this package.

## Version note

The extracted implementation originally reported `0.1.0-alpha`. Packaging completion normalizes that same alpha stage to the PEP 440 canonical version `0.1.0a0`; this is a metadata/version-format normalization, not a claim of a stable 1.0 runtime. The historical architecture document was labeled document version `1.0.0` with status `DRAFT`, and that document version remains separate from the runtime version.
