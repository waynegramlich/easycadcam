#!/usr/bin/env python3
"""Check layers for consistency (`T.d~8` #i04, #S1).

```
python3 -m APPLICATION check_layers [DIR...]
```

checks each `DIR` as a layer (a notes tree when its `_layer.toml`
says so, else a shop), or the package's own layers when none is
given, and prints one line per issue, then a hint for each filter
that picks nothing in them (`T.g~6` #k50).  It reports only, never
fixes (#i06).  The exit status is 1 when an Important issue is found.
"""

import sys
from collections.abc import Sequence
from pathlib import Path

from . import application
from .filters import (
    Catalog,
    Filter,
    FilterError,
    idle_filters,
    read_catalog,
)
from .layers import Layer, LayerKind, package_layers
from .nags import contents_nags
from .overlay.checks import Issue, Severity, check_layers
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
    issues: list[Issue] = check_layers(layers, application.current().checks())
    layer: Layer
    for layer in layers:
        issues += contents_nags(layer)
    issue: Issue
    for issue in sorted(issues):
        print(issue)

    # The filters picking nothing in the shops checked: hints only
    # (`T.g~6` #k50).
    try:
        catalog: Catalog = read_catalog()
    except FilterError as error:
        print(f"Views: {error}")
    else:
        shops: list[Path] = [
            path
            for layer in layers
            if layer.kind == LayerKind.SHOP and layer.root.is_dir()
            for path in layer.root.rglob("*")
        ]
        name: str
        # A state is known in the GUI only: those filters are left out.
        stateless: list[Filter] = [
            each for each in catalog.filters if not each.state
        ]
        for name in idle_filters(stateless, shops):
            print(
                f"Hint: the filter {name!r} picks nothing in these "
                "layers (it may pick only what a user's shop holds)"
            )
    return int(any(issue.severity == Severity.IMPORTANT for issue in issues))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
