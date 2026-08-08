from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan, PatchStatus


def op(oid: str, kind: PatchOperationType, target: Path, params: dict[str, object], *, required: bool = True) -> PatchOperation:
    return PatchOperation(oid, kind, target, params, required=required)


def plan(ops, *, backups: bool = True, validate_python: bool = True) -> PatchPlan:
    return PatchPlan("integration", "Advanced integration", "1.0", "integration", ops, backups, validate_python)


class AdvancedIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.engine = PatchEngine()

    def test_operation_chaining_uses_in_memory_result(self) -> None:
        target = self.root / "a.txt"
        target.write_text("alpha", encoding="utf-8")
        result = self.engine.execute(plan([
            op("r1", PatchOperationType.REPLACE_TEXT, target, {"old_text": "alpha", "new_text": "beta"}),
            op("r2", PatchOperationType.REPLACE_TEXT, target, {"old_text": "beta", "new_text": "gamma"}),
        ]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "gamma")
        self.assertEqual(result.summary.successful_operations, 2)

    def test_write_file_then_replace_text_on_new_file_in_same_plan(self) -> None:
        target = self.root / "new.txt"
        result = self.engine.execute(plan([
            op("create", PatchOperationType.WRITE_FILE, target, {"content": "alpha"}),
            op("replace", PatchOperationType.REPLACE_TEXT, target, {"old_text": "alpha", "new_text": "beta"}),
        ]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "beta")
        self.assertTrue(result.file_changes[0].created)

    def test_empty_file_creation_succeeds_end_to_end(self) -> None:
        target = self.root / "empty.txt"
        result = self.engine.execute(plan([op("create", PatchOperationType.WRITE_FILE, target, {"content": ""})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertTrue(target.exists())
        self.assertEqual(target.read_text(encoding="utf-8"), "")
        self.assertTrue(result.file_changes[0].changed)
        self.assertTrue(result.file_changes[0].created)

    def test_multi_file_plan_reports_each_change_once(self) -> None:
        first = self.root / "first.txt"
        second = self.root / "second.txt"
        first.write_text("a", encoding="utf-8")
        second.write_text("x", encoding="utf-8")
        result = self.engine.execute(plan([
            op("a1", PatchOperationType.REPLACE_TEXT, first, {"old_text": "a", "new_text": "b"}),
            op("a2", PatchOperationType.INSERT_AFTER, first, {"anchor": "b", "content": "c"}),
            op("b1", PatchOperationType.REPLACE_TEXT, second, {"old_text": "x", "new_text": "y"}),
        ]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(result.summary.changed_files, 2)
        self.assertEqual(len(result.file_changes), 2)
        self.assertEqual(result.summary.backup_files, 2)

    def test_optional_failure_does_not_prevent_python_validation_of_later_change(self) -> None:
        target = self.root / "a.py"
        target.write_text("value = 1\n", encoding="utf-8")
        result = self.engine.execute(plan([
            op("optional", PatchOperationType.REPLACE_TEXT, target, {"old_text": "missing", "new_text": "x"}, required=False),
            op("valid", PatchOperationType.REPLACE_TEXT, target, {"old_text": "1", "new_text": "2"}),
        ]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(result.summary.failed_operations, 1)
        self.assertEqual(target.read_text(encoding="utf-8"), "value = 2\n")

    def test_optional_failure_only_can_yield_success_with_failed_operation_count(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        result = self.engine.execute(plan([
            op("optional", PatchOperationType.REPLACE_TEXT, target, {"old_text": "missing", "new_text": "x"}, required=False)
        ]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(result.summary.total_operations, 1)
        self.assertEqual(result.summary.failed_operations, 1)
        self.assertEqual(result.summary.changed_files, 0)
        self.assertEqual(target.read_text(encoding="utf-8"), "a")

    def test_python_compile_failure_is_structured_separately_from_ast_failure(self) -> None:
        target = self.root / "a.py"
        target.write_text("value = 1\n", encoding="utf-8")
        import py_compile
        compile_error = py_compile.PyCompileError(SyntaxError, SyntaxError("compile failed"), "x.py")
        with patch("patch_engine.engine.py_compile.compile", side_effect=compile_error):
            result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "1", "new_text": "2"})]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Compilation validation failed", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "value = 1\n")

    def test_non_python_change_skips_python_compiler(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        with patch("patch_engine.engine.py_compile.compile") as compiler:
            result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "a", "new_text": "b"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        compiler.assert_not_called()

    def test_unchanged_python_file_skips_python_compiler(self) -> None:
        target = self.root / "a.py"
        target.write_text("value = 1\n", encoding="utf-8")
        with patch("patch_engine.engine.py_compile.compile") as compiler:
            result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "1", "new_text": "1"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        compiler.assert_not_called()

    def test_existing_backup_is_refreshed_with_current_original(self) -> None:
        target = self.root / "a.txt"
        backup = self.root / "a.txt.bak"
        target.write_text("current", encoding="utf-8")
        backup.write_text("stale", encoding="utf-8")
        result = self.engine.execute(plan([op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "current", "new_text": "new"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(backup.read_text(encoding="utf-8"), "current")

    def test_created_nested_python_file_is_validated_and_written(self) -> None:
        target = self.root / "nested" / "module.py"
        result = self.engine.execute(plan([op("w", PatchOperationType.WRITE_FILE, target, {"content": "value = 1\n"})]))
        self.assertEqual(result.status, PatchStatus.SUCCESS)
        self.assertEqual(target.read_text(encoding="utf-8"), "value = 1\n")

    def test_result_preserves_patch_identity_on_failure(self) -> None:
        target = self.root / "missing.txt"
        custom = PatchPlan("patch-x", "X", "9.9", "desc", [op("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "a", "new_text": "b"})])
        result = self.engine.execute(custom)
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertEqual(result.patch_id, "patch-x")
        self.assertEqual(result.patch_version, "9.9")


if __name__ == "__main__":
    unittest.main()
