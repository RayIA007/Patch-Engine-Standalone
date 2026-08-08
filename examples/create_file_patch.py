from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from patch_engine import PatchEngine, PatchOperation, PatchOperationType, PatchPlan


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="patch_engine_example_write_") as temp_dir:
        target = Path(temp_dir) / "generated" / "READY.txt"
        plan = PatchPlan(
            patch_id="example-write-001",
            name="Create a marker file",
            version="1.0.0",
            description="Safe WriteFile example.",
            operations=[
                PatchOperation(
                    operation_id="write-marker",
                    operation_type=PatchOperationType.WRITE_FILE,
                    target_file=target,
                    parameters={"content": "ready\n", "overwrite": False},
                )
            ],
        )
        result = PatchEngine().execute(plan)
        print(result.status.value)
        print(target.read_text(encoding="utf-8"), end="")
        return 0 if result.status.value == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
