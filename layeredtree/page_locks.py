"""Which pages the GUI does not change, and why (`T.d~8` #j46): their
[Edit] is greyed, saying why, rather than the page greyed in the
tree.  No Qt here.
"""

from pathlib import Path

from . import application, filters

# Trees whose pages the GUI does not change, beside the package's and
# the followed sources' (the application's `read_only()`): the issues layers,
# Internal, the followed notes, each with why; the app fills it as it
# reads the tree.
LOCKED_TREES: dict[Path, str] = {}


# Function `page_lock()`:
def page_lock(path: Path) -> str:
    """Return why a page may not be edited, "" when it may be.

    Arguments:
    * `path` (`Path`): The page's file.

    Returns:
    * (`str`): Why not, or "".
    """
    where: Path = path.resolve()
    tree: Path
    why: str
    for tree, why in LOCKED_TREES.items():
        if where.is_relative_to(tree.resolve()):
            return why

    # A shipped view's, filter's or mark's (`T.g~6` #k58).
    kind: filters.Kind
    for kind in filters.Kind:
        shipped: Path
        for shipped in filters.shipped_places(kind):
            if where.is_relative_to(shipped.resolve()):
                return (
                    f"Read only: one of the shipped {kind}; [Copy to Mine] "
                    "on its node makes your own copy to change"
                )
    return application.current().read_only(where)
