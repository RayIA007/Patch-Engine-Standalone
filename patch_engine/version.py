"""
Version information for the Patch Engine.

This module is intentionally independent from the rest of the component so
the Patch Engine version can be inspected without initializing the execution
engine or importing implementation modules.
"""

from __future__ import annotations


VERSION_MAJOR = 0
VERSION_MINOR = 1
VERSION_PATCH = 0
VERSION_STAGE = "alpha"

VERSION_INFO = (
    VERSION_MAJOR,
    VERSION_MINOR,
    VERSION_PATCH,
    VERSION_STAGE,
)

# PEP 440 canonical alpha version used by Python distribution metadata.
# This represents the same 0.1.0 alpha stage as the original
# standalone extraction label ``0.1.0-alpha``.
__version__ = "0.1.0a0"

PATCH_ENGINE_NAME = "Patch Engine"


__all__ = [
    "PATCH_ENGINE_NAME",
    "VERSION_INFO",
    "VERSION_MAJOR",
    "VERSION_MINOR",
    "VERSION_PATCH",
    "VERSION_STAGE",
    "__version__",
]
