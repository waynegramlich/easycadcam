"""Which pages the GUI does not change, and why (`T.d~8` #j46): their
[Edit] is greyed, saying why, rather than the page greyed in the
tree.  No Qt here.
"""

from pathlib import Path

from .shops import is_read_only

# Trees whose pages the GUI does not change, beside the package's and
# the followed sources' (`is_read_only()`): the issues layers,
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
    if is_read_only(where):
        return "Read only: a page shipped with scraftcam or a followed source"
    return ""
