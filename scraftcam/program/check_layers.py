#!/usr/bin/env python3
"""Check layers for consistency (`T.d~8` #i04, #S1).

```
python3 -m scraftcam.program.check_layers [DIR...]
```

checks each `DIR` as a layer (a notes tree when its `_layer.toml`
says so, else a shop), or the package's own layers when none is
given, and prints one line per issue.  It reports only, never fixes
(#i06).  The exit status is 1 when an Important issue is found.
"""

import sys
from collections.abc import Sequence
from pathlib import Path

from overlay_tree_gui.layers import Layer, LayerKind, package_layers
from overlay_tree_gui.overlay.checks import Issue, Severity, check_layers

from .shop_checks import CHECKS
from .sources import layer_in


# Function `layer_of()`:
def layer_of(directory: Path) -> Layer:
    """Return a directory as a layer, read only: its `_layer.toml`
    names its kind, else it is a shop.

    Arguments:
    * `directory` (`Path`): The layer's root.

    Returns:
    * (`Layer`): The layer, named by its directory.
    """
    kind: LayerKind = LayerKind.SHOP
    found: tuple[Path, str, str] | None = layer_in(directory)
    if found is not None and found[0] == directory and found[1] == "notes":
        kind = LayerKind.NOTES
    return Layer(directory.name, directory, kind, writable=False)


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Check the layers named (default: the package's) and print the
    issues.

    Arguments:
    * `arguments` (`Sequence[str]`): The layers' directories.

    Returns:
    * (`int`): 1 when an Important issue is found, else 0.
    """
    layers: list[Layer] = (
        [layer_of(Path(argument)) for argument in arguments]
        if arguments
        else package_layers()
    )
    issues: list[Issue] = check_layers(layers, CHECKS)
    issue: Issue
    for issue in issues:
        print(issue)
    return int(any(issue.severity == Severity.IMPORTANT for issue in issues))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
