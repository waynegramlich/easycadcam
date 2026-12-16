"""A node's tree path (`T.ge~4` #u38h): its layer's name, then its
path inside the layer, as `/(gui_guide)/using/trees/README.md`, the
same on every machine, where a file's path is not.

A recording names a drawing editor by its file's tree path, so that
it replays on another machine, from another checkout, with another
home.  No Qt here: the GUI gives the layers' directories.
"""

from pathlib import Path, PurePosixPath

# A tree path starts so: `/(LAYER)`.
OPEN: str = "/("
CLOSE: str = ")"


# Function `tree_path()`:
def tree_path(file: Path, roots: dict[str, Path]) -> str:
    """Return a file's tree path: the layer holding it (the one whose
    directory is nearest it, when layers nest), then its path inside.

    Arguments:
    * `file` (`Path`): The file or directory.
    * `roots` (`dict[str, Path]`): Each layer's directory, by its
      name.

    Returns:
    * (`str`): `/(LAYER)/PATH`, `/(LAYER)` for a layer's directory,
      or "" when no layer holds it.
    """
    # The nearest layer: the longest directory holding the file.
    found: Path = file.resolve()
    best: tuple[int, str, PurePosixPath] | None = None
    name: str
    root: Path
    for name, root in roots.items():
        top: Path = root.resolve()
        if found == top or top in found.parents:
            inside: PurePosixPath = PurePosixPath(
                found.relative_to(top).as_posix()
            )
            depth: int = len(top.parts)
            if best is None or depth > best[0]:
                best = (depth, name, inside)
    if best is None:
        return ""
    head: str = f"{OPEN}{best[1]}{CLOSE}"
    return head if str(best[2]) == "." else f"{head}/{best[2]}"


# Function `file_path()`:
def file_path(path: str, roots: dict[str, Path]) -> Path | None:
    """Return the file a tree path names (`tree_path()`'s reverse).

    Arguments:
    * `path` (`str`): The tree path, `/(LAYER)/PATH`.
    * `roots` (`dict[str, Path]`): Each layer's directory, by its
      name.

    Returns:
    * (`Path | None`): The file, there or not; None when the path is
      not a tree path or names no layer.
    """
    if not path.startswith(OPEN) or CLOSE not in path:
        return None
    name: str
    rest: str
    name, _, rest = path[len(OPEN) :].partition(CLOSE)
    if name not in roots or (rest and not rest.startswith("/")):
        return None
    inside: str = rest.lstrip("/")
    return roots[name] / inside if inside else roots[name]
