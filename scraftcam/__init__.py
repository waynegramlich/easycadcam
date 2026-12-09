"""`scraftcam`: 3-axis CNC milling for SolidCraft."""

import overlay_tree_gui
from overlay_tree_gui import identity

from .program import places

# The release number, written into each `.nc` file's setup comments.
__version__: str = "0.1.0"

# The generic GUI's application is `scraftcam`, before any of its
# modules is imported (`T.g~6` #j35, #S4).
identity.use(
    identity.Identity(
        name="scraftcam",
        guide=places.GUIDE,
        project=places.PROJECT,
        pins_file=places.PINS_FILE,
        version=__version__,
        main_module="scraftcam",
        shipped=(
            identity.Shipped("guide", places.GUIDE),
            identity.Shipped("gui_guide", overlay_tree_gui.GUIDE),
            identity.Shipped("example_shop", places.EXAMPLE_SHOP),
            identity.Shipped("example_notes", places.EXAMPLE_NOTES, True),
        ),
        documents=(
            "Shops.md",
            "Tool_Models.md",
            "scraftcam/program/gui/README.md",
            "scraftcam/README.md",
            "scraftcam/layers/guide",
            "scraftcam/layers/example_shop",
        ),
        old_name="scraftcnc",
        application="scraftcam.program.application:ScraftcamApplication",
        library=places.EXAMPLE_SHOP / "shop.toml",
        views=places.LAYERS / "views",
        filters=places.LAYERS / "filters",
        marks=places.LAYERS / "marks",
    )
)
