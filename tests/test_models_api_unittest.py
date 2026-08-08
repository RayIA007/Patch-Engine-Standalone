from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

import patch_engine
from patch_engine import (
    FileChange,
    OperationResult,
    PatchOperation,
    PatchOperationType,
    PatchPlan,
    PatchResult,
    PatchStatus,
    PatchSummary,
)


class VersionAndPublicApiTests(unittest.TestCase):
    def test_public_identity(self) -> None:
        self.assertEqual(patch_engine.PATCH_ENGINE_NAME, "Patch Engine")
        self.assertEqual(patch_engine.__version__, "0.1.0-alpha")
        self.assertEqual(patch_engine.VERSION_INFO, (0, 1, 0, "alpha"))

    def test_all_exports_are_available(self) -> None:
        missing = [name for name in patch_engine.__all__ if not hasattr(patch_engine, name)]
        self.assertEqual(missing, [])


class EnumContractTests(unittest.TestCase):
    def test_operation_type_values_are_stable(self) -> None:
        self.assertEqual(
            [item.value for item in PatchOperationType],
            [
                "replace_text",
                "insert_before",
                "insert_after",
                "replace_method_body",
                "ensure_import",
                "write_file",
            ],
        )

    def test_patch_status_values_are_stable(self) -> None:
        self.assertEqual(
            [item.value for item in PatchStatus],
            ["pending", "success", "failed", "skipped", "rolled_back"],
        )


class DataclassContractTests(unittest.TestCase):
    def test_patch_operation_defaults(self) -> None:
        op = PatchOperation(
            operation_id="op-1",
            operation_type=PatchOperationType.REPLACE_TEXT,
            target_file=Path("a.txt"),
        )
        self.assertEqual(dict(op.parameters), {})
        self.assertEqual(op.description, "")
        self.assertTrue(op.required)

    def test_patch_plan_defaults_enable_safety(self) -> None:
        plan = PatchPlan(
            patch_id="p-1",
            name="Plan",
            version="1",
            description="",
            operations=(),
        )
        self.assertTrue(plan.create_backups)
        self.assertTrue(plan.validate_python)

    def test_public_models_are_frozen(self) -> None:
        op = PatchOperation(
            operation_id="op-1",
            operation_type=PatchOperationType.REPLACE_TEXT,
            target_file=Path("a.txt"),
        )
        with self.assertRaises(FrozenInstanceError):
            op.operation_id = "changed"  # type: ignore[misc]

    def test_operation_result_preserves_error_field(self) -> None:
        result = OperationResult(
            operation_id="op-1",
            operation_type=PatchOperationType.REPLACE_TEXT,
            target_file=Path("a.txt"),
            status=PatchStatus.FAILED,
            changed=False,
            error="boom",
        )
        self.assertEqual(result.error, "boom")

    def test_file_change_defaults(self) -> None:
        change = FileChange(target_file=Path("a.txt"), changed=False)
        self.assertFalse(change.created)
        self.assertIsNone(change.backup_file)
        self.assertFalse(change.restored)

    def test_patch_summary_fields(self) -> None:
        summary = PatchSummary(1, 1, 0, 0, 1, 1, 0)
        self.assertEqual(summary.total_operations, 1)
        self.assertEqual(summary.successful_operations, 1)
        self.assertEqual(summary.changed_files, 1)
        self.assertEqual(summary.backup_files, 1)

    def test_patch_result_fields(self) -> None:
        summary = PatchSummary(0, 0, 0, 0, 0, 0, 0)
        result = PatchResult(
            patch_id="p-1",
            patch_version="1",
            status=PatchStatus.SUCCESS,
            operation_results=(),
            file_changes=(),
            summary=summary,
        )
        self.assertEqual(result.patch_id, "p-1")
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertIsNone(result.error)


if __name__ == "__main__":
    unittest.main()
