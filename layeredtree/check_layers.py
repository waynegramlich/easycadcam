#!/usr/bin/env python3
"""Check sources for consistency (`T.d~8` #i04, #S1).

```
python3 -m APPLICATION check_sources [DIR...]
```

checks each `DIR` as a source (of the flavor its `SOURCE.toml`
names, else the application's own tree), or the package's own
sources when none is given, and prints one line per issue, then a
hint for each filter that picks nothing in them (`T.g~6` #k50).  It
reports only, never fixes (#i06).  The exit status is 1 when an
Important issue is found.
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
from .layers import (
    Layer,
    Mode,
    SourceFile,
    SourceFileError,
    package_layers,
    read_source_file,
)
from .nags import contents_nags
from .overlay.checks import Issue, Severity, check_layers


# Function `layer_of()`:
def layer_of(directory: Path) -> Layer:
    """Return a directory as a source, read-only: its `SOURCE.toml`
    (or old `_layer.toml`) names its flavor, else it is the
    application's own tree (`T.was~7` #w65).

    Arguments:
    * `directory` (`Path`): The source's top.

    Returns:
    * (`Layer`): The source, named by its directory.
    """
    flavor: str = application.tree_flavor()
    try:
        about: SourceFile | None = read_source_file(directory)
    except SourceFileError:
        about = None  # The checker reports it (`overlay/checks.py`).
    if about is not None:
        flavor = about.flavor
    return Layer(directory.name, directory, flavor, Mode.READ_ONLY)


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
    issues: list[Issue] = check_layers(layers, application.all_checks())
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
            if not layer.notes and layer.root.is_dir()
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
