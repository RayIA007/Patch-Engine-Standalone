from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan, PatchStatus


def operation(target: Path, kind: PatchOperationType = PatchOperationType.REPLACE_TEXT, *, operation_id: str = "op", parameters: dict[str, object] | None = None) -> PatchOperation:
    if parameters is None:
        parameters = {"old_text": "a", "new_text": "b"}
    return PatchOperation(operation_id, kind, target, parameters)


def make_plan(ops, *, backups: bool = True, validate_python: bool = True) -> PatchPlan:
    return PatchPlan("fs", "Filesystem", "1.0", "filesystem tests", ops, backups, validate_python)


class FilesystemErrorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.engine = PatchEngine()

    def test_read_permission_error_is_structured(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        with patch("pathlib.Path.read_text", side_effect=PermissionError("denied")):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Permission denied while reading", result.error or "")

    def test_read_os_error_is_structured(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        with patch("pathlib.Path.read_text", side_effect=OSError("device error")):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to read target file", result.error or "")

    def test_non_utf8_input_is_reported_as_read_error(self) -> None:
        target = self.root / "binary.txt"
        target.write_bytes(b"\xff\xfe\xfd")
        result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to decode target file", result.error or "")
        self.assertNotIn("Unexpected Patch Engine failure", result.error or "")

    def test_write_permission_error_is_structured_and_rolls_back(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        real_write_text = Path.write_text
        def fail_target_write(path_obj, data, *args, **kwargs):
            if path_obj == target:
                raise PermissionError("denied")
            return real_write_text(path_obj, data, *args, **kwargs)
        with patch("pathlib.Path.write_text", new=fail_target_write):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Permission denied while writing", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "a")

    def test_write_os_error_is_structured_and_rolls_back(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        real_write_text = Path.write_text
        def fail_target_write(path_obj, data, *args, **kwargs):
            if path_obj == target:
                raise OSError("disk full")
            return real_write_text(path_obj, data, *args, **kwargs)
        with patch("pathlib.Path.write_text", new=fail_target_write):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to write", result.error or "")
        self.assertEqual(target.read_text(encoding="utf-8"), "a")

    def test_parent_directory_creation_os_error_is_structured(self) -> None:
        target = self.root / "nested" / "new.txt"
        real_mkdir = Path.mkdir
        def fail_parent(path_obj, *args, **kwargs):
            if path_obj == target.parent:
                raise OSError("mkdir failed")
            return real_mkdir(path_obj, *args, **kwargs)
        with patch("pathlib.Path.mkdir", new=fail_parent):
            result = self.engine.execute(make_plan([operation(target, PatchOperationType.WRITE_FILE, parameters={"content": "x"})]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to write", result.error or "")
        self.assertFalse(target.exists())

    def test_unicode_encode_error_is_reported_as_write_error_and_new_file_removed(self) -> None:
        target = self.root / "surrogate.txt"
        result = self.engine.execute(make_plan([
            operation(target, PatchOperationType.WRITE_FILE, parameters={"content": "\ud800"})
        ], validate_python=False))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unable to encode content", result.error or "")
        self.assertFalse(target.exists())

    def test_target_file_must_be_path(self) -> None:
        bad = PatchOperation("bad", PatchOperationType.REPLACE_TEXT, "a.txt", {"old_text": "a", "new_text": "b"})  # type: ignore[arg-type]
        result = self.engine.execute(make_plan([bad]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("pathlib.Path", result.error or "")

    def test_root_path_without_name_is_rejected(self) -> None:
        root = Path(root_anchor())
        result = self.engine.execute(make_plan([operation(root)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("invalid target file", result.error or "")

    def test_invalid_operation_object_is_rejected(self) -> None:
        result = self.engine.execute(make_plan(["not-an-operation"]))  # type: ignore[list-item]
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("invalid operation object", result.error or "")

    def test_empty_operation_id_is_rejected(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        result = self.engine.execute(make_plan([operation(target, operation_id=" ")]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("non-empty operation_id", result.error or "")

    def test_unsupported_operation_type_is_structured(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        bad = PatchOperation("bad", "bogus", target, {})  # type: ignore[arg-type]
        result = self.engine.execute(make_plan([bad]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("operation_type must be a PatchOperationType", result.error or "")

    def test_unexpected_operation_handler_failure_is_captured(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        class BrokenHandler:
            def apply(self, **kwargs):
                raise RuntimeError("boom")
        with patch("patch_engine.engine.get_operation_handler", return_value=BrokenHandler()):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertEqual(result.operation_results[0].message, "Unexpected operation failure.")
        self.assertIn("boom", result.operation_results[0].error or "")

    def test_unexpected_engine_failure_is_captured(self) -> None:
        target = self.root / "a.txt"
        target.write_text("a", encoding="utf-8")
        with patch.object(self.engine, "_load_file_states", side_effect=RuntimeError("unexpected")):
            result = self.engine.execute(make_plan([operation(target)]))
        self.assertEqual(result.status, PatchStatus.FAILED)
        self.assertIn("Unexpected Patch Engine failure: unexpected", result.error or "")


def root_anchor() -> str:
    anchor = Path.cwd().anchor
    return anchor or "/"


if __name__ == "__main__":
    unittest.main()
