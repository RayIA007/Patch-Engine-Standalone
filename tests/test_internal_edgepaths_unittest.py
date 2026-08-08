from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from patch_engine import OperationResult, PatchEngine, PatchOperation, PatchOperationType, PatchPlan, PatchStatus
from patch_engine.engine import _FileState
from patch_engine.exceptions import PatchConflictError
from patch_engine.operations import InsertAfterOperation, ReplaceMethodBodyOperation, WriteFileOperation


class InternalEdgePathTests(unittest.TestCase):
    def test_insert_after_empty_content_is_noop(self) -> None:
        operation = PatchOperation("i", PatchOperationType.INSERT_AFTER, Path("a.txt"), {"anchor": "a", "content": ""})
        output = InsertAfterOperation().apply(content="a", operation=operation, target_file=Path("a.txt"))
        self.assertFalse(output.changed)
        self.assertEqual(output.content, "a")

    def test_replace_method_empty_ast_body_defensive_path(self) -> None:
        handler = ReplaceMethodBodyOperation()
        operation = PatchOperation("r", PatchOperationType.REPLACE_METHOD_BODY, Path("a.py"), {"method_name": "f", "new_body": "return 2"})
        fake = ast.FunctionDef(name="f", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=[], decorator_list=[])
        with patch.object(handler, "_find_candidates", return_value=[fake]):
            with self.assertRaises(PatchConflictError):
                handler.apply(content="def f():\n    pass\n", operation=operation, target_file=Path("a.py"))

    def test_replace_method_missing_end_lineno_defensive_path(self) -> None:
        handler = ReplaceMethodBodyOperation()
        operation = PatchOperation("r", PatchOperationType.REPLACE_METHOD_BODY, Path("a.py"), {"method_name": "f", "new_body": "return 2"})
        fake = ast.FunctionDef(name="f", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=[ast.Pass(lineno=2, col_offset=4)], decorator_list=[], lineno=1, col_offset=0)
        fake.end_lineno = None
        with patch.object(handler, "_find_candidates", return_value=[fake]):
            with self.assertRaises(PatchConflictError):
                handler.apply(content="def f():\n    pass\n", operation=operation, target_file=Path("a.py"))

    def test_write_file_overwrite_true_same_content_is_noop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "a.txt"
            target.write_text("same", encoding="utf-8")
            operation = PatchOperation("w", PatchOperationType.WRITE_FILE, target, {"content": "same", "overwrite": True})
            output = WriteFileOperation().apply(content="same", operation=operation, target_file=target)
            self.assertFalse(output.changed)

    def test_build_result_counts_skipped_operation(self) -> None:
        engine = PatchEngine()
        target = Path("a.txt")
        patch_plan = PatchPlan("p", "P", "1", "", [PatchOperation("x", PatchOperationType.REPLACE_TEXT, target, {})])
        skipped = OperationResult("x", PatchOperationType.REPLACE_TEXT, target, PatchStatus.SKIPPED, False)
        result = engine._build_patch_result(patch_plan=patch_plan, status=PatchStatus.SUCCESS, operation_results=[skipped], file_states=[], message="done")
        self.assertEqual(result.summary.skipped_operations, 1)

    def test_unexpected_failure_can_also_report_rollback_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "a.txt"
            target.write_text("a", encoding="utf-8")
            operation = PatchOperation("r", PatchOperationType.REPLACE_TEXT, target, {"old_text": "a", "new_text": "b"})
            patch_plan = PatchPlan("p", "P", "1", "", [operation], create_backups=False)
            engine = PatchEngine()
            original_write = engine._write_changed_files
            def unexpected(states):
                # states are already marked changed by successful in-memory execution.
                raise RuntimeError("unexpected write layer crash")
            with patch.object(engine, "_write_changed_files", side_effect=unexpected):
                result = engine.execute(patch_plan)
            self.assertEqual(result.status, PatchStatus.FAILED)
            self.assertIn("Unexpected Patch Engine failure", result.error or "")
            self.assertIn("Rollback also failed", result.error or "")


if __name__ == "__main__":
    unittest.main()
