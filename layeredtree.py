#!/usr/bin/env python3
"""Start `easycadcam` from this checkout: `layeredtree.py [ARGUMENTS...]`, the
same as `python3 -m easycadcam [ARGUMENTS...]` here (`T.g~6` #m27,
#m28; the clone's own state with a `.clone.toml`, #m25).
"""

import runpy
import sys
from pathlib import Path

# The checkout's top first on the path, wherever this is run from.
sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_module("easycadcam", run_name="__main__", alter_sys=True)
