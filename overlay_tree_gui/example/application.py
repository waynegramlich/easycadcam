"""The example's hooks (`T.g~6` #S7): the generic ones, but for the
file that marks a tree's root, `tree.toml`."""

from overlay_tree_gui.application import Application

from ..overrides import override

# The file at a tree's root.
ROOT_FILE: str = "tree.toml"


# Class `ExampleApplication`:
class ExampleApplication(Application):
    """A tree is a directory holding `tree.toml`; all else is generic.

    Attributes:
    * (none)
    """

    @override
    def root_file(self) -> str:
        """Return `tree.toml`, which marks a tree's root."""
        return ROOT_FILE
