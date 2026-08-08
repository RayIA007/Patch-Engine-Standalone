from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan, PatchStatus
from patch_engine.engine import _FileState


def op(operation_id: str, kind: PatchOperationType, target: Path, parameters: dict[str, object], *, required: bool = True) -> PatchOperation:
    return PatchOperation(operation_id, kind, target, parameters, required=required)


def plan(operations, *, backups: bool = True, validate_python: bool = True) -> PatchPlan:
    return PatchPlan("safety", "Safety", "1.0", "safety tests", operations, backups, validate_python)


class BackupAndRollbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.engine = PatchEngine()

    def test_backups_can_be_disabled_for_successful_existing_file_change(self) -> None:
        target = self.root / "a.txt"
        target.write_text("old", encoding="utf-8")
        result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "old", "new_text": "new"})], backups=False))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "new")
        self.assertFalse(target.with_suffix(".txt.bak").exists())
        self.assertEqual(result.summary.backup_files, 0)

    def test_new_file_never_receives_backup(self) -> None:
        target = self.root / "new.txt"
        result = self.engine.execute(plan([op("w", PatchOperationType.WRITE_FILE, target, {"content": "x"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertFalse(target.with_suffix(".txt.bak").exists())
        self.assertIsNone(result.file_changes[0].backup_file)

    def test_existing_noop_still_has_preexecution_backup(self) -> None:
        target = self.root / "same.txt"
        target.write_text("same", encoding="utf-8")
        result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "same", "new_text": "same"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertFalse(result.file_changes[0].changed)
        self.assertEqual(target.with_suffix(".txt.bak").read_text(encoding="utf-8"), "same")
        self.assertEqual(result.summary.backup_files, 1)

    def test_required_failure_after_in_memory_change_restores_existing_file(self) -> None:
        target = self.root / "a.txt"
        target.write_text("alpha", encoding="utf-8")
        result = self.engine.execute(plan([
            op("first", PatchOperationType.REPLACE_TEXT, target, {"old_text": "alpha", "new_text": "beta"}),
            op("fail", PatchOperationType.REPLACE_TEXT, target, {"old_text": "missing", "new_text": "x"}),
        ]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertEqual(target.read_text(encoding="utf-8"), "alpha")
        self.assertTrue(result.file_changes[0].restored)
        self.assertEqual(result.summary.rolled_back_files, 1)

    def test_required_failure_after_new_file_change_does_not_materialize_file(self) -> None:
        target = self.root / "new.txt"
        result = self.engine.execute(plan([
            op("create", PatchOperationType.WRITE_FILE, target, {"content": "created"}),
            op("fail", PatchOperationType.REPLACE_TEXT, target, {"old_text": "missing", "new_text": "x"}),
        ]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertFalse(target.exists())
        self.assertFalse(result.file_changes[0].restored)

    def test_python_validation_failure_marks_existing_file_restored(self) -> None:
        target = self.root / "a.py"
        target.write_text("value = 1\n", encoding="utf-8")
        result = self.engine.execute(plan([op("w", PatchOperationType.WRITE_FILE, target, {"content": "def bad(:\n", "overwrite": True})]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertEqual(target.read_text(encoding="utf-8"), "value = 1\n")
        self.assertTrue(result.file_changes[0].restored)
        self.assertEqual(result.summary.rolled_back_files, 1)

    def test_python_validation_failure_for_new_file_leaves_no_file(self) -> None:
        target = self.root / "new.py"
        result = self.engine.execute(plan([op("w", PatchOperationType.WRITE_FILE, target, {"content": "def bad(:\n"})]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertFalse(target.exists())
        self.assertFalse(result.file_changes[0].restored)

    def test_failure_without_backups_reports_rollback_failure(self) -> None:
        target = self.root / "a.txt"
        target.write_text("alpha", encoding="utf-8")
        result = self.engine.execute(plan([
            op("first", PatchOperationType.REPLACE_TEXT, target, {"old_text": "alpha", "new_text": "beta"}),
            op("fail", PatchOperationType.REPLACE_TEXT, target, {"old_text": "missing", "new_text": "x"}),
        ], backups=False))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Rollback also failed", result.error or "")
        self.assertIn("Backup for", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "alpha")

    def test_rollback_copy_failure_is_returned_as_patch_rollback_error(self) -> None:
        target = self.root / "a.txt"
        backup = self.root / "a.txt.bak"
        target.write_text("changed", encoding="utf-8")
        backup.write_text("original", encoding="utf-8")
        state = _FileState(target, "original", "changed", True, changed=True, backup_file=backup)
        with patch("patch_engine.engine.shutil.copy2", side_effect=OSError("restore failed")):
            error = self.engine._rollback_safely([state])
        self.assertIsNotNone(error)
        self.assertIn("restore failed", str(error))
        self.assertFalse(state.restored)

    def test_rollback_missing_backup_is_reported(self) -> None:
        target = self.root / "a.txt"
        state = _FileState(target, "original", "changed", True, changed=True, backup_file=None)
        error = self.engine._rollback_safely([state])
        self.assertIsNotNone(error)
        self.assertIn("was not found", str(error))

    def test_rollback_removes_materialized_new_file(self) -> None:
        target = self.root / "new.txt"
        target.write_text("partial", encoding="utf-8")
        state = _FileState(target, "", "partial", False, changed=True)
        error = self.engine._rollback_safely([state])
        self.assertIsNone(error)
        self.assertFalse(target.exists())
        self.assertTrue(state.restored)

    def test_rollback_ignores_unchanged_state(self) -> None:
        target = self.root / "a.txt"
        target.write_text("same", encoding="utf-8")
        state = _FileState(target, "same", "same", True, changed=False)
        error = self.engine._rollback_safely([state])
        self.assertIsNone(error)
        self.assertFalse(state.restored)
        self.assertEqual(target.read_text(encoding="utf-8"), "same")

    def test_rollback_new_file_already_absent_is_successful_noop(self) -> None:
        target = self.root / "absent.txt"
        state = _FileState(target, "", "planned", False, changed=True)
        error = self.engine._rollback_safely([state])
        self.assertIsNone(error)
        self.assertFalse(state.restored)

    def test_best_effort_rollback_continues_after_one_restore_failure(self) -> None:
        first = self.root / "first.txt"
        first_bak = self.root / "first.txt.bak"
        second = self.root / "second.txt"
        second_bak = self.root / "second.txt.bak"
        first.write_text("changed-1", encoding="utf-8")
        first_bak.write_text("original-1", encoding="utf-8")
        second.write_text("changed-2", encoding="utf-8")
        second_bak.write_text("original-2", encoding="utf-8")
        states = [
            _FileState(first, "original-1", "changed-1", True, changed=True, backup_file=first_bak),
            _FileState(second, "original-2", "changed-2", True, changed=True, backup_file=second_bak),
        ]
        real_copy2 = __import__("shutil").copy2
        def selective_copy(src, dst, *args, **kwargs):
            if Path(dst) == first:
                raise OSError("first restore failed")
            return real_copy2(src, dst, *args, **kwargs)
        with patch("patch_engine.engine.shutil.copy2", side_effect=selective_copy):
            error = self.engine._rollback_safely(states)
        self.assertIsNotNone(error)
        self.assertEqual(first.read_text(encoding="utf-8"), "changed-1")
        self.assertEqual(second.read_text(encoding="utf-8"), "original-2")
        self.assertTrue(states[1].restored)

    def test_backup_path_collision_with_another_target_is_rejected_before_copy(self) -> None:
        target = self.root / "data.txt"
        backup_named_target = self.root / "data.txt.bak"
        target.write_text("primary", encoding="utf-8")
        backup_named_target.write_text("secondary", encoding="utf-8")
        result = self.engine.execute(plan([
            op("a", PatchOperationType.REPLACE_TEXT, target, {"old_text": "primary", "new_text": "changed"}),
            op("b", PatchOperationType.REPLACE_TEXT, backup_named_target, {"old_text": "secondary", "new_text": "changed-secondary"}),
        ]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("backup path", (result.error or "").lower())
        self.assertEqual(target.read_text(encoding="utf-8"), "primary")
        self.assertEqual(backup_named_target.read_text(encoding="utf-8"), "secondary")


if __name__ == "__main__":
    unittest.main()
