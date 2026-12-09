"""Tests that each of `layeredtree`'s modules imports first and
alone, as a test file or a command may import it (`T.g~6` #k42: a
circular import, `page_states` and `application`, broke
`test_doc_pages` when run alone after the split)."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

import layeredtree

# The package's own modules, not its sub-packages: those import Qt.
PACKAGE: Path = Path(layeredtree.__file__).parent


class ImportAloneTest(unittest.TestCase):
    """Each module imported first, in an interpreter of its own."""

    def test_each_module(self) -> None:
        """No module fails when it is the first one imported."""
        environment: dict[str, str] = {
            **os.environ,
            "LAYEREDTREE_APP": "easycadcam",
        }
        failed: list[str] = []
        module: Path
        for module in sorted(PACKAGE.glob("*.py")):
            if module.stem.startswith("_"):
                continue
            name: str = f"layeredtree.{module.stem}"
            done: subprocess.CompletedProcess[str] = subprocess.run(
                [sys.executable, "-c", f"import {name}"],
                capture_output=True,
                text=True,
                check=False,
                env=environment,
                cwd=PACKAGE.parent,
                timeout=60,
            )
            if done.returncode:
                failed.append(
                    f"{name}: {done.stderr.strip().splitlines()[-1]}"
                )
        self.assertEqual(failed, [])


if __name__ == "__main__":
    unittest.main()
