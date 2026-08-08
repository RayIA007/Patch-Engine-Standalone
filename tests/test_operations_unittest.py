from __future__ import annotations

import unittest
from pathlib import Path

from patch_engine import (
    DuplicateTargetError,
    EnsureImportOperation,
    InsertAfterOperation,
    InsertBeforeOperation,
    PatchAlreadyAppliedError,
    PatchConflictError,
    PatchOperation,
    PatchOperationError,
    PatchOperationType,
    ReplaceMethodBodyOperation,
    ReplaceTextOperation,
    TargetNotFoundError,
    UnsupportedOperationError,
    WriteFileOperation,
    get_operation_handler,
)
from patch_engine.operations import OPERATION_REGISTRY


TARGET = Path("sample.py")


def operation(
    operation_type: PatchOperationType,
    parameters: object,
    *,
    operation_id: str = "op-1",
    target_file: Path = TARGET,
) -> PatchOperation:
    return PatchOperation(
        operation_id=operation_id,
        operation_type=operation_type,
        target_file=target_file,
        parameters=parameters,  # type: ignore[arg-type]
    )


class ReplaceTextOperationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = ReplaceTextOperation()

    def test_replaces_exact_single_match(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": "beta"},
        )
        result = self.handler.apply(content="alpha\n", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "beta\n")
        self.assertTrue(result.changed)

    def test_identical_source_and_destination_is_noop(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": "alpha"},
        )
        result = self.handler.apply(content="alpha\n", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "alpha\n")
        self.assertFalse(result.changed)

    def test_missing_old_text_with_new_text_present_is_already_applied(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": "beta"},
        )
        with self.assertRaises(PatchAlreadyAppliedError):
            self.handler.apply(content="beta\n", operation=op, target_file=TARGET)

    def test_missing_old_text_raises_target_not_found(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": "beta"},
        )
        with self.assertRaises(TargetNotFoundError):
            self.handler.apply(content="gamma\n", operation=op, target_file=TARGET)

    def test_duplicate_old_text_raises_duplicate_target(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": "beta"},
        )
        with self.assertRaises(DuplicateTargetError):
            self.handler.apply(content="alpha alpha", operation=op, target_file=TARGET)

    def test_new_text_may_be_empty(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "alpha", "new_text": ""},
        )
        result = self.handler.apply(content="alpha\n", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "\n")
        self.assertTrue(result.changed)

    def test_old_text_must_be_non_empty_string(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_TEXT,
            {"old_text": "", "new_text": "beta"},
        )
        with self.assertRaises(PatchOperationError):
            self.handler.apply(content="alpha", operation=op, target_file=TARGET)


class InsertOperationTests(unittest.TestCase):
    def test_insert_before_success(self) -> None:
        handler = InsertBeforeOperation()
        op = operation(
            PatchOperationType.INSERT_BEFORE,
            {"anchor": "world", "content": "hello "},
        )
        result = handler.apply(content="world\n", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "hello world\n")
        self.assertTrue(result.changed)

    def test_insert_before_is_idempotent(self) -> None:
        handler = InsertBeforeOperation()
        op = operation(
            PatchOperationType.INSERT_BEFORE,
            {"anchor": "world", "content": "hello "},
        )
        result = handler.apply(content="hello world\n", operation=op, target_file=TARGET)
        self.assertFalse(result.changed)
        self.assertEqual(result.content, "hello world\n")

    def test_insert_after_success(self) -> None:
        handler = InsertAfterOperation()
        op = operation(
            PatchOperationType.INSERT_AFTER,
            {"anchor": "hello", "content": " world"},
        )
        result = handler.apply(content="hello\n", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "hello world\n")
        self.assertTrue(result.changed)

    def test_insert_after_is_idempotent(self) -> None:
        handler = InsertAfterOperation()
        op = operation(
            PatchOperationType.INSERT_AFTER,
            {"anchor": "hello", "content": " world"},
        )
        result = handler.apply(content="hello world\n", operation=op, target_file=TARGET)
        self.assertFalse(result.changed)

    def test_empty_insertion_is_noop(self) -> None:
        handler = InsertBeforeOperation()
        op = operation(
            PatchOperationType.INSERT_BEFORE,
            {"anchor": "hello", "content": ""},
        )
        result = handler.apply(content="hello\n", operation=op, target_file=TARGET)
        self.assertFalse(result.changed)

    def test_duplicate_anchor_is_rejected(self) -> None:
        handler = InsertAfterOperation()
        op = operation(
            PatchOperationType.INSERT_AFTER,
            {"anchor": "x", "content": "y"},
        )
        with self.assertRaises(DuplicateTargetError):
            handler.apply(content="x x", operation=op, target_file=TARGET)

    def test_missing_anchor_is_rejected(self) -> None:
        handler = InsertBeforeOperation()
        op = operation(
            PatchOperationType.INSERT_BEFORE,
            {"anchor": "missing", "content": "x"},
        )
        with self.assertRaises(TargetNotFoundError):
            handler.apply(content="present", operation=op, target_file=TARGET)


class ReplaceMethodBodyOperationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = ReplaceMethodBodyOperation()

    def test_replaces_module_function_body(self) -> None:
        source = "def greet(name: str) -> str:\n    return name\n"
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"method_name": "greet", "new_body": "return name.upper()"},
        )
        result = self.handler.apply(content=source, operation=op, target_file=TARGET)
        self.assertIn("    return name.upper()\n", result.content)
        self.assertTrue(result.changed)

    def test_replaces_class_method_body(self) -> None:
        source = (
            "class Service:\n"
            "    def greet(self, name: str) -> str:\n"
            "        return name\n"
        )
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {
                "class_name": "Service",
                "method_name": "greet",
                "new_body": "return name.strip()",
            },
        )
        result = self.handler.apply(content=source, operation=op, target_file=TARGET)
        self.assertIn("        return name.strip()\n", result.content)

    def test_replaces_async_function_body(self) -> None:
        source = "async def load() -> int:\n    return 1\n"
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"method_name": "load", "new_body": "return 2"},
        )
        result = self.handler.apply(content=source, operation=op, target_file=TARGET)
        self.assertIn("    return 2\n", result.content)

    def test_missing_method_is_rejected(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"method_name": "missing", "new_body": "pass"},
        )
        with self.assertRaises(TargetNotFoundError):
            self.handler.apply(
                content="def present():\n    pass\n",
                operation=op,
                target_file=TARGET,
            )

    def test_duplicate_module_function_is_rejected(self) -> None:
        source = "def f():\n    pass\n\ndef f():\n    pass\n"
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"method_name": "f", "new_body": "return 1"},
        )
        with self.assertRaises(DuplicateTargetError):
            self.handler.apply(content=source, operation=op, target_file=TARGET)

    def test_duplicate_class_name_is_rejected(self) -> None:
        source = (
            "class Service:\n"
            "    def f(self):\n"
            "        pass\n\n"
            "class Service:\n"
            "    def f(self):\n"
            "        pass\n"
        )
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"class_name": "Service", "method_name": "f", "new_body": "return 1"},
        )
        with self.assertRaises(DuplicateTargetError):
            self.handler.apply(content=source, operation=op, target_file=TARGET)

    def test_invalid_python_source_is_conflict(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"method_name": "f", "new_body": "return 1"},
        )
        with self.assertRaises(PatchConflictError):
            self.handler.apply(content="def f(:\n", operation=op, target_file=TARGET)

    def test_class_name_must_be_string_or_none(self) -> None:
        op = operation(
            PatchOperationType.REPLACE_METHOD_BODY,
            {"class_name": 123, "method_name": "f", "new_body": "pass"},
        )
        with self.assertRaises(PatchOperationError):
            self.handler.apply(
                content="def f():\n    pass\n",
                operation=op,
                target_file=TARGET,
            )


class EnsureImportOperationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = EnsureImportOperation()

    def test_adds_import_to_empty_source(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "import os"},
        )
        result = self.handler.apply(content="", operation=op, target_file=TARGET)
        self.assertEqual(result.content, "import os\n")
        self.assertTrue(result.changed)

    def test_existing_exact_import_is_noop(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "from pathlib import Path"},
        )
        source = "from pathlib import Path\n\nvalue = 1\n"
        result = self.handler.apply(content=source, operation=op, target_file=TARGET)
        self.assertEqual(result.content, source)
        self.assertFalse(result.changed)

    def test_import_is_inserted_after_docstring_and_future_imports(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "import os"},
        )
        source = (
            '"""module docs"""\n'
            "from __future__ import annotations\n"
            "\n"
            "VALUE = 1\n"
        )
        result = self.handler.apply(content=source, operation=op, target_file=TARGET)
        expected_prefix = (
            '"""module docs"""\n'
            "from __future__ import annotations\n"
            "import os\n"
        )
        self.assertTrue(result.content.startswith(expected_prefix))

    def test_non_import_statement_is_rejected(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "value = 1"},
        )
        with self.assertRaises(PatchOperationError):
            self.handler.apply(content="", operation=op, target_file=TARGET)

    def test_multiple_import_statements_are_rejected(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "import os\nimport sys"},
        )
        with self.assertRaises(PatchOperationError):
            self.handler.apply(content="", operation=op, target_file=TARGET)

    def test_invalid_target_python_source_is_conflict(self) -> None:
        op = operation(
            PatchOperationType.ENSURE_IMPORT,
            {"import_statement": "import os"},
        )
        with self.assertRaises(PatchConflictError):
            self.handler.apply(content="def broken(:\n", operation=op, target_file=TARGET)


class WriteFileOperationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = WriteFileOperation()

    def test_creates_new_file_content_in_memory(self) -> None:
        op = operation(
            PatchOperationType.WRITE_FILE,
            {"content": "created\n"},
            target_file=Path("new-file.txt"),
        )
        result = self.handler.apply(
            content="",
            operation=op,
            target_file=Path("new-file.txt"),
        )
        self.assertEqual(result.content, "created\n")
        self.assertTrue(result.changed)

    def test_existing_file_requires_explicit_overwrite(self) -> None:
        target = Path(__file__)
        op = operation(
            PatchOperationType.WRITE_FILE,
            {"content": "different"},
            target_file=target,
        )
        with self.assertRaises(PatchConflictError):
            self.handler.apply(content="original", operation=op, target_file=target)

    def test_existing_file_can_be_overwritten(self) -> None:
        target = Path(__file__)
        op = operation(
            PatchOperationType.WRITE_FILE,
            {"content": "different", "overwrite": True},
            target_file=target,
        )
        result = self.handler.apply(content="original", operation=op, target_file=target)
        self.assertEqual(result.content, "different")
        self.assertTrue(result.changed)

    def test_same_content_is_noop_without_overwrite(self) -> None:
        target = Path(__file__)
        op = operation(
            PatchOperationType.WRITE_FILE,
            {"content": "same"},
            target_file=target,
        )
        result = self.handler.apply(content="same", operation=op, target_file=target)
        self.assertFalse(result.changed)

    def test_overwrite_parameter_must_be_boolean(self) -> None:
        op = operation(
            PatchOperationType.WRITE_FILE,
            {"content": "x", "overwrite": "yes"},
            target_file=Path("new-file.txt"),
        )
        with self.assertRaises(PatchOperationError):
            self.handler.apply(content="", operation=op, target_file=Path("new-file.txt"))


class OperationInfrastructureTests(unittest.TestCase):
    def test_registry_contains_all_official_operation_types(self) -> None:
        self.assertEqual(set(OPERATION_REGISTRY), set(PatchOperationType))

    def test_get_operation_handler_returns_registered_handler(self) -> None:
        for operation_type in PatchOperationType:
            with self.subTest(operation_type=operation_type):
                self.assertIs(get_operation_handler(operation_type), OPERATION_REGISTRY[operation_type])

    def test_unsupported_operation_type_is_rejected(self) -> None:
        with self.assertRaises(UnsupportedOperationError):
            get_operation_handler("unknown")  # type: ignore[arg-type]

    def test_handler_rejects_wrong_operation_type(self) -> None:
        handler = ReplaceTextOperation()
        op = operation(
            PatchOperationType.INSERT_BEFORE,
            {"anchor": "a", "content": "b"},
        )
        with self.assertRaises(PatchOperationError):
            handler.apply(content="a", operation=op, target_file=TARGET)

    def test_parameters_must_be_mapping(self) -> None:
        handler = ReplaceTextOperation()
        op = operation(PatchOperationType.REPLACE_TEXT, ["not", "mapping"])
        with self.assertRaises(PatchOperationError):
            handler.apply(content="a", operation=op, target_file=TARGET)


if __name__ == "__main__":
    unittest.main()
