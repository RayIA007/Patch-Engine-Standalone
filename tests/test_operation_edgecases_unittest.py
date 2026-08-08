from __future__ import annotations

import unittest
from pathlib import Path

from patch_engine import PatchOperation, PatchOperationType
from patch_engine.exceptions import PatchOperationError, TargetNotFoundError
from patch_engine.operations import EnsureImportOperation, InsertAfterOperation, InsertBeforeOperation, ReplaceMethodBodyOperation, ReplaceTextOperation, WriteFileOperation


TARGET = Path("sample.py")


def make(kind: PatchOperationType, params: dict[str, object], operation_id: str = "op") -> PatchOperation:
    return PatchOperation(operation_id, kind, TARGET, params)


class OperationEdgeCaseTests(unittest.TestCase):
    def test_replace_text_new_text_must_be_string(self) -> None:
        with self.assertRaises(PatchOperationError):
            ReplaceTextOperation().apply(content="a", operation=make(PatchOperationType.REPLACE_TEXT, {"old_text": "a", "new_text": 1}), target_file=TARGET)

    def test_insert_before_anchor_must_be_string(self) -> None:
        with self.assertRaises(PatchOperationError):
            InsertBeforeOperation().apply(content="a", operation=make(PatchOperationType.INSERT_BEFORE, {"anchor": 1, "content": "x"}), target_file=TARGET)

    def test_insert_after_content_must_be_string(self) -> None:
        with self.assertRaises(PatchOperationError):
            InsertAfterOperation().apply(content="a", operation=make(PatchOperationType.INSERT_AFTER, {"anchor": "a", "content": 1}), target_file=TARGET)

    def test_replace_method_blank_body_is_rejected_after_dedent(self) -> None:
        source = "def f():\n    return 1\n"
        with self.assertRaises(PatchOperationError):
            ReplaceMethodBodyOperation().apply(content=source, operation=make(PatchOperationType.REPLACE_METHOD_BODY, {"method_name": "f", "new_body": "\n   \n"}), target_file=TARGET)

    def test_replace_method_missing_class_is_target_not_found(self) -> None:
        source = "class A:\n    def f(self):\n        return 1\n"
        with self.assertRaises(TargetNotFoundError):
            ReplaceMethodBodyOperation().apply(content=source, operation=make(PatchOperationType.REPLACE_METHOD_BODY, {"class_name": "Missing", "method_name": "f", "new_body": "return 2"}), target_file=TARGET)

    def test_replace_method_preserves_crlf(self) -> None:
        source = "def f():\r\n    return 1\r\n"
        output = ReplaceMethodBodyOperation().apply(content=source, operation=make(PatchOperationType.REPLACE_METHOD_BODY, {"method_name": "f", "new_body": "return 2"}), target_file=TARGET)
        self.assertIn("\r\n", output.content)
        self.assertNotIn("\n", output.content.replace("\r\n", ""))

    def test_replace_method_multiline_body_indentation(self) -> None:
        source = "class A:\n    def f(self):\n        return 1\n"
        output = ReplaceMethodBodyOperation().apply(content=source, operation=make(PatchOperationType.REPLACE_METHOD_BODY, {"class_name": "A", "method_name": "f", "new_body": "if True:\n    return 2\nreturn 3"}), target_file=TARGET)
        self.assertIn("        if True:\n            return 2\n        return 3\n", output.content)
        compile(output.content, "sample.py", "exec")

    def test_replace_method_idempotent_exact_body(self) -> None:
        source = "def f():\n    return 2\n"
        output = ReplaceMethodBodyOperation().apply(content=source, operation=make(PatchOperationType.REPLACE_METHOD_BODY, {"method_name": "f", "new_body": "return 2"}), target_file=TARGET)
        self.assertFalse(output.changed)
        self.assertEqual(output.content, source)

    def test_ensure_import_invalid_syntax_is_rejected(self) -> None:
        with self.assertRaises(PatchOperationError):
            EnsureImportOperation().apply(content="", operation=make(PatchOperationType.ENSURE_IMPORT, {"import_statement": "from import"}), target_file=TARGET)

    def test_ensure_import_blank_statement_is_rejected(self) -> None:
        with self.assertRaises(PatchOperationError):
            EnsureImportOperation().apply(content="", operation=make(PatchOperationType.ENSURE_IMPORT, {"import_statement": "   "}), target_file=TARGET)

    def test_ensure_import_preserves_crlf(self) -> None:
        source = "\"\"\"doc\"\"\"\r\nfrom __future__ import annotations\r\nvalue = 1\r\n"
        output = EnsureImportOperation().apply(content=source, operation=make(PatchOperationType.ENSURE_IMPORT, {"import_statement": "import os"}), target_file=TARGET)
        self.assertIn("from __future__ import annotations\r\nimport os\r\n", output.content)

    def test_ensure_import_inserts_at_top_without_docstring_or_future(self) -> None:
        output = EnsureImportOperation().apply(content="value = 1\n", operation=make(PatchOperationType.ENSURE_IMPORT, {"import_statement": "import os"}), target_file=TARGET)
        self.assertTrue(output.content.startswith("import os\n"))

    def test_write_file_can_create_empty_file_in_memory(self) -> None:
        target = Path("missing-empty.txt")
        self.assertFalse(target.exists())
        output = WriteFileOperation().apply(content="", operation=PatchOperation("w", PatchOperationType.WRITE_FILE, target, {"content": ""}), target_file=target)
        self.assertTrue(output.changed)
        self.assertEqual(output.content, "")
        self.assertIn("created", output.message)

    def test_write_file_existing_empty_file_is_noop(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "empty.txt"
            target.write_text("", encoding="utf-8")
            output = WriteFileOperation().apply(content="", operation=PatchOperation("w", PatchOperationType.WRITE_FILE, target, {"content": ""}), target_file=target)
            self.assertFalse(output.changed)


if __name__ == "__main__":
    unittest.main()
