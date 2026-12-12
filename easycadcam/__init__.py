"""`easycadcam`: 3-axis CNC milling for SolidCraft."""

import layeredtree
from layeredtree import identity

from .program import places
from .program.gui import cad_units  # noqa: F401  (its lengths, `T.ge~4` #m65)
from .version import __version__ as __version__

# The generic GUI's application is `easycadcam`, before any of its
# modules is imported (`T.g~6` #j35, #S4).
identity.use(
    identity.Identity(
        name="easycadcam",
        guide=places.GUIDE,
        project=places.PROJECT,
        pins_file=places.PINS_FILE,
        version=__version__,
        main_module="easycadcam",
        shipped=(
            identity.Shipped("guide", places.GUIDE),
            identity.Shipped("gui_guide", layeredtree.GUIDE),
            identity.Shipped("example_shop", places.EXAMPLE_SHOP),
            identity.Shipped("example_notes", places.EXAMPLE_NOTES, True),
        ),
        documents=(
            "easycadcam/docs/Shops.md",
            "easycadcam/docs/Tool_Models.md",
            "easycadcam/program/gui/README.md",
            "easycadcam/README.md",
            "easycadcam/program/README.md",
            "easycadcam/layers/guide",
            "easycadcam/layers/example_shop",
        ),
        front_page="easycadcam/README.md",
        old_name="scraftcam",
        application="easycadcam.program.application:EasycadcamApplication",
        library=places.EXAMPLE_SHOP / "shop.toml",
        views=places.LAYERS / "views",
        filters=places.LAYERS / "filters",
        marks=places.LAYERS / "marks",
    )
)
