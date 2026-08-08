from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan, PatchStatus


class PlanValidationRobustnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.target = self.root / "a.txt"
        self.target.write_text("a", encoding="utf-8")
        self.engine = PatchEngine()

    def valid_op(self) -> PatchOperation:
        return PatchOperation("op", PatchOperationType.REPLACE_TEXT, self.target, {"old_text": "a", "new_text": "b"})

    def valid_plan(self, **changes) -> PatchPlan:
        values = dict(
            patch_id="p",
            name="Plan",
            version="1.0",
            description="desc",
            operations=[self.valid_op()],
            create_backups=True,
            validate_python=True,
        )
        values.update(changes)
        return PatchPlan(**values)

    def assert_validation_failure(self, candidate: PatchPlan, text: str) -> None:
        result = self.engine.execute(candidate)
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn(text, result.error or "")
        self.assertNotIn("Unexpected Patch Engine failure", result.error or "")

    def test_patch_id_must_be_string(self) -> None:
        self.assert_validation_failure(self.valid_plan(patch_id=None), "patch_id must be a string")  # type: ignore[arg-type]

    def test_name_must_be_string(self) -> None:
        self.assert_validation_failure(self.valid_plan(name=123), "name must be a string")  # type: ignore[arg-type]

    def test_version_must_be_string(self) -> None:
        self.assert_validation_failure(self.valid_plan(version=None), "version must be a string")  # type: ignore[arg-type]

    def test_create_backups_must_be_boolean(self) -> None:
        self.assert_validation_failure(self.valid_plan(create_backups="yes"), "create_backups must be boolean")  # type: ignore[arg-type]

    def test_validate_python_must_be_boolean(self) -> None:
        self.assert_validation_failure(self.valid_plan(validate_python=1), "validate_python must be boolean")  # type: ignore[arg-type]

    def test_operations_must_be_sequence_not_generator(self) -> None:
        generated = (item for item in [self.valid_op()])
        self.assert_validation_failure(self.valid_plan(operations=generated), "operations must be a sequence")  # type: ignore[arg-type]

    def test_operation_id_must_be_string(self) -> None:
        bad = PatchOperation(None, PatchOperationType.REPLACE_TEXT, self.target, {"old_text": "a", "new_text": "b"})  # type: ignore[arg-type]
        self.assert_validation_failure(self.valid_plan(operations=[bad]), "operation_id must be a string")

    def test_operation_type_must_be_official_enum(self) -> None:
        bad = PatchOperation("op", "replace_text", self.target, {"old_text": "a", "new_text": "b"})  # type: ignore[arg-type]
        self.assert_validation_failure(self.valid_plan(operations=[bad]), "operation_type must be a PatchOperationType")

    def test_operation_parameters_must_be_mapping(self) -> None:
        bad = PatchOperation("op", PatchOperationType.REPLACE_TEXT, self.target, [])  # type: ignore[arg-type]
        self.assert_validation_failure(self.valid_plan(operations=[bad]), "parameters must be a mapping")

    def test_operation_required_must_be_boolean(self) -> None:
        bad = PatchOperation("op", PatchOperationType.REPLACE_TEXT, self.target, {"old_text": "a", "new_text": "b"}, required="yes")  # type: ignore[arg-type]
        self.assert_validation_failure(self.valid_plan(operations=[bad]), "required must be boolean")

    def test_tuple_operations_remain_valid(self) -> None:
        result = self.engine.execute(self.valid_plan(operations=(self.valid_op(),)))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(self.target.read_text(encoding="utf-8"), "b")


if __name__ == "__main__":
    unittest.main()
