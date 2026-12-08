"""The overlay tree GUI's own example (`T.g~6` #S7, #j31): the GUI
run on a plain directory tree, with no application but this one.

Importing it makes it the application (`identity.use()`), so it can
not share a process with another (`scraftcam`):
```
python3 -m overlay_tree_gui.example [--headless]
```
"""

from pathlib import Path

import overlay_tree_gui
from overlay_tree_gui import identity

# The example's files, in the package.
HERE: Path = Path(__file__).resolve().parent
PACKAGE: Path = HERE.parent
TREE: Path = HERE / "tree"
GUIDE: Path = HERE / "guide"

identity.use(
    identity.Identity(
        name="tree_example",
        guide=GUIDE,
        project=PACKAGE.parent,
        pins_file=PACKAGE / "data" / "pins.toml",
        main_module="overlay_tree_gui.example",
        shipped=(
            identity.Shipped("guide", GUIDE),
            identity.Shipped("gui_guide", overlay_tree_gui.GUIDE),
            identity.Shipped("example_tree", TREE),
        ),
        application="overlay_tree_gui.example.application:ExampleApplication",
        library=TREE / "tree.toml",
    )
)
