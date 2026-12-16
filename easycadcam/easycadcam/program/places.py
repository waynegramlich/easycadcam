"""Where the package's own files are (`T.d~8` #g05, The Package).

The package holds `program/` (all the code), `layers/` (the trees
it ships: the Guide, the example shop, the example notes) and
`data/` (the program's own files).  Code finds them here, never by
counting `__file__`'s parents itself, so a module can move without
its paths breaking.
"""

from pathlib import Path

# The package's directories (`easycadcam/` and the three below it).
PROGRAM: Path = Path(__file__).resolve().parent
PACKAGE: Path = PROGRAM.parent
LAYERS: Path = PACKAGE / "layers"
DATA: Path = PACKAGE / "data"

# The part's top above the package (only meaningful in a checkout):
# its own repository's top once the parts split (`T.pr~6` #s88).
PROJECT: Path = PACKAGE.parent

# The layers the package ships (#g05c, #g05d, #g05i).
GUIDE: Path = LAYERS / "guide"
EXAMPLE_SHOP: Path = LAYERS / "example_shop"
EXAMPLE_NOTES: Path = LAYERS / "example_notes"

# The program's own data files (#g05j).
SCHEMAS: Path = DATA / "schemas"
PINS_FILE: Path = DATA / "pins.toml"
PLOT_TEMPLATE: Path = DATA / "plot_template.html"

# The code's dotted name (`easycadcam.program`), for `python3 -m` and
# `importlib`, so that no module name is spelled out.
PROGRAM_NAME: str = __package__ or "easycadcam.program"
