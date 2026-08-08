from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="patch_engine_example_text_") as temp_dir:
        target = Path(temp_dir) / "message.txt"
        target.write_text("mode=development\n", encoding="utf-8")

        plan = PatchPlan(
            patch_id="example-text-001",
            name="Replace one exact value",
            version="1.0.0",
            description="Safe text replacement example.",
            operations=[
                PatchOperation(
                    operation_id="replace-mode",
                    operation_type=PatchOperationType.REPLACE_TEXT,
                    target_file=target,
                    parameters={
                        "old_text": "mode=development",
                        "new_text": "mode=testing",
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
