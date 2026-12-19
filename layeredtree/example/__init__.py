"""The layered tree GUI's own example (`T.g~6` #S7, #j31): the GUI
run on a plain directory tree, with no application but this one.

Importing it makes it the application (`identity.use()`), so it can
not share a process with another (`easycadcam`):
```
python3 -m layeredtree.example [--headless]
```
"""

from pathlib import Path

import layeredtree
from layeredtree import identity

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
        main_module="layeredtree.example",
        # The repository's front page, the top-level `README.md`, is
        # made from the guide's (`T.pr~6` #s79b).
        front_page="layeredtree/README.md",
        shipped=(
            identity.Shipped("guide", GUIDE),
            identity.Shipped("gui_guide", layeredtree.GUIDE),
            identity.Shipped("example_tree", TREE),
        ),
        application="layeredtree.example.application:ExampleApplication",
        library=TREE / "tree.toml",
        pages_port=8771,
    )
)
