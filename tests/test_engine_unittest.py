from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from patch_engine import (
    PatchEngine,
    PatchOperation,
    PatchOperationType,
    PatchPlan,
    PatchStatus,
)


def make_operation(
    operation_id: str,
    operation_type: PatchOperationType,
    target_file: Path,
    parameters: dict[str, object],
    *,
    required: bool = True,
) -> PatchOperation:
    return PatchOperation(
        operation_id=operation_id,
        operation_type=operation_type,
        target_file=target_file,
        parameters=parameters,
        required=required,
    )


def make_plan(
    operations: tuple[PatchOperation, ...] | list[PatchOperation],
    *,
    patch_id: str = "plan-1",
    name: str = "Plan",
    version: str = "1.0.0",
    create_backups: bool = True,
    validate_python: bool = True,
) -> PatchPlan:
    return PatchPlan(
        patch_id=patch_id,
        name=name,
        version=version,
        description="test plan",
        operations=operations,
        create_backups=create_backups,
        validate_python=validate_python,
    )


class PatchEngineExecutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.engine = PatchEngine()

    def test_replace_text_success_creates_backup_and_summary(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            )
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "beta\n")
        self.assertEqual(target.with_suffix(".txt.bak").read_text(encoding="utf-8"), "alpha\n")
        self.assertEqual(result.summary.total_operations, 1)
        self.assertEqual(result.summary.successful_operations, 1)
        self.assertEqual(result.summary.failed_operations, 0)
        self.assertEqual(result.summary.changed_files, 1)
        self.assertEqual(result.summary.backup_files, 1)

    def test_multiple_operations_on_same_file_use_one_backup(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\nomega\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            ),
            make_operation(
                "insert",
                PatchOperationType.INSERT_BEFORE,
                target,
                {"anchor": "omega", "content": "before-"},
            ),
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(result.summary.total_operations, 2)
        self.assertEqual(result.summary.changed_files, 1)
        self.assertEqual(result.summary.backup_files, 1)
        self.assertEqual(target.read_text(encoding="utf-8"), "beta\nbefore-omega\n")

    def test_write_file_creates_missing_parent_directories(self) -> None:
        target = self.root / "nested" / "deep" / "created.txt"
        plan = make_plan([
            make_operation(
                "create",
                PatchOperationType.WRITE_FILE,
                target,
                {"content": "ready\n"},
            )
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "ready\n")
        self.assertEqual(result.summary.backup_files, 0)
        self.assertTrue(result.file_changes[0].created)

    def test_invalid_python_change_is_rejected_before_write(self) -> None:
        target = self.root / "sample.py"
        target.write_text("value = 1\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "break-python",
                PatchOperationType.WRITE_FILE,
                target,
                {"content": "def broken(:\n", "overwrite": True},
            )
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("AST validation failed", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "value = 1\n")

    def test_python_validation_can_be_disabled_explicitly(self) -> None:
        target = self.root / "sample.py"
        target.write_text("value = 1\n", encoding="utf-8")
        plan = make_plan(
            [
                make_operation(
                    "write-invalid",
                    PatchOperationType.WRITE_FILE,
                    target,
                    {"content": "def broken(:\n", "overwrite": True},
                )
            ],
            validate_python=False,
        )

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "def broken(:\n")

    def test_required_operation_failure_stops_later_operations(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "fail",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "missing", "new_text": "x"},
            ),
            make_operation(
                "should-not-run",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            ),
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertEqual(len(result.operation_results), 1)
        self.assertEqual(result.operation_results[0].status, PatchStatus.FAILED)
        self.assertEqual(target.read_text(encoding="utf-8"), "alpha\n")

    def test_optional_operation_failure_allows_later_operations(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "optional-fail",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "missing", "new_text": "x"},
                required=False,
            ),
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            ),
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(len(result.operation_results), 2)
        self.assertEqual(result.summary.failed_operations, 1)
        self.assertEqual(result.summary.successful_operations, 1)
        self.assertEqual(target.read_text(encoding="utf-8"), "beta\n")

    def test_missing_non_write_target_returns_failed_result(self) -> None:
        target = self.root / "missing.txt"
        plan = make_plan([
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "a", "new_text": "b"},
            )
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("does not exist", result.error or "")
        self.assertFalse(target.exists())

    def test_directory_target_returns_failed_result(self) -> None:
        target = self.root / "folder"
        target.mkdir()
        plan = make_plan([
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "a", "new_text": "b"},
            )
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("not a regular file", result.error or "")

    def test_duplicate_operation_ids_are_rejected(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "same-id",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            ),
            make_operation(
                "same-id",
                PatchOperationType.INSERT_AFTER,
                target,
                {"anchor": "alpha", "content": "!"},
            ),
        ])

        result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Duplicate operation_id", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "alpha\n")

    def test_empty_patch_metadata_is_rejected(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        op = make_operation(
            "replace",
            PatchOperationType.REPLACE_TEXT,
            target,
            {"old_text": "alpha", "new_text": "beta"},
        )

        cases = [
            make_plan([op], patch_id=""),
            make_plan([op], name=""),
            make_plan([op], version=""),
        ]
        for plan in cases:
            with self.subTest(plan=plan):
                result = self.engine.execute(plan)
                self.assertEqual(result.status, PatchStatus.FAILED)

    def test_empty_operations_are_rejected(self) -> None:
        result = self.engine.execute(make_plan([]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("contains no operations", result.error or "")

    def test_backup_failure_returns_failed_result_without_modifying_target(self) -> None:
        target = self.root / "sample.txt"
        target.write_text("alpha\n", encoding="utf-8")
        plan = make_plan([
            make_operation(
                "replace",
                PatchOperationType.REPLACE_TEXT,
                target,
                {"old_text": "alpha", "new_text": "beta"},
            )
        ])

        with patch("patch_engine.engine.shutil.copy2", side_effect=OSError("copy failed")):
            result = self.engine.execute(plan)

        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to create backup", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "alpha\n")

    def test_non_patch_plan_input_returns_structured_failure(self) -> None:
        result = self.engine.execute("not-a-plan")  # type: ignore[arg-type]
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("requires a PatchPlan instance", result.error or "")


if __name__ == "__main__":
    unittest.main()
