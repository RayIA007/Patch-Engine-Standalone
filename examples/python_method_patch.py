from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan


SOURCE = '''class NameService:\n    def normalize(self, value: str) -> str:\n        return value\n'''


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="patch_engine_example_python_") as temp_dir:
        target = Path(temp_dir) / "service.py"
        target.write_text(SOURCE, encoding="utf-8")
        plan = PatchPlan(
            patch_id="example-python-001",
            name="Replace a Python method body",
            version="1.0.0",
            description="AST-located method-body example.",
            operations=[
                PatchOperation(
                    operation_id="normalize-name",
                    operation_type=PatchOperationType.REPLACE_METHOD_BODY,
                    target_file=target,
                    parameters={
                        "class_name": "NameService",
                        "method_name": "normalize",
                        "new_body": "return value.strip().title()\n",
                    },
                )
            ],
        )
        result = PatchEngine().execute(plan)
        print(result.status.value)
        print(target.read_text(encoding="utf-8"), end="")
        return 0 if result.status.value == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
