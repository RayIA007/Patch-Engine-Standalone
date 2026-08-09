"""Packaging metadata tests for the standalone Patch Engine distribution."""

from __future__ import annotations

import re
import tomllib
import unittest
from pathlib import Path

import patch_engine


ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
MANIFEST = ROOT / "MANIFEST.in"


class PackagingMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))

    def test_pyproject_exists(self) -> None:
        self.assertTrue(PYPROJECT.is_file())

    def test_setuptools_build_backend_is_declared(self) -> None:
        build_system = self.config["build-system"]
        self.assertEqual(build_system["build-backend"], "setuptools.build_meta")
        self.assertTrue(
            any(requirement.startswith("setuptools") for requirement in build_system["requires"])
        )

    def test_distribution_name_is_explicit(self) -> None:
        self.assertEqual(self.config["project"]["name"], "patch-engine-standalone")

    def test_version_is_single_sourced_from_runtime(self) -> None:
        project = self.config["project"]
        dynamic = self.config["tool"]["setuptools"]["dynamic"]
        self.assertIn("version", project["dynamic"])
        self.assertEqual(dynamic["version"]["attr"], "patch_engine.version.__version__")

    def test_runtime_version_is_pep440_canonical_alpha(self) -> None:
        self.assertEqual(patch_engine.__version__, "0.1.0a0")
        self.assertRegex(patch_engine.__version__, re.compile(r"^0\.1\.0a0$"))

    def test_python_baseline_is_explicit(self) -> None:
        self.assertEqual(self.config["project"]["requires-python"], ">=3.14")

    def test_runtime_has_no_external_dependencies(self) -> None:
        self.assertEqual(self.config["project"]["dependencies"], [])

    def test_only_runtime_package_is_installed(self) -> None:
        setuptools_config = self.config["tool"]["setuptools"]
        self.assertEqual(setuptools_config["packages"], ["patch_engine"])
        self.assertFalse(setuptools_config["include-package-data"])

    def test_readme_is_distribution_description(self) -> None:
        self.assertEqual(self.config["project"]["readme"], "README.md")
        self.assertTrue((ROOT / "README.md").is_file())

    def test_repository_metadata_points_to_standalone_repo(self) -> None:
        urls = self.config["project"]["urls"]
        self.assertEqual(
            urls["Repository"],
            "https://github.com/RayIA007/Patch-Engine-Standalone",
        )

    def test_source_distribution_manifest_includes_public_material(self) -> None:
        content = MANIFEST.read_text(encoding="utf-8")
        self.assertIn("recursive-include docs *.md", content)
        self.assertIn("recursive-include examples *.py", content)
        self.assertIn("recursive-include tests *.py", content)
        self.assertNotIn("SHA256SUMS.txt", content)


if __name__ == "__main__":
    unittest.main(verbosity=2)
