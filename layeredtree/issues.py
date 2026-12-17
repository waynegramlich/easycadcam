"""The issues layers, written when the checker runs (`T.d~8` #i07,
#i13, #i18, #S3).

Every issue the checker finds is a note on a whole node (`notes.Note`
with `node` set) in one of three notes layers: "Important" and
"Other", under `~/easycadcam/issues/` (`important/`, `other/`), and
"Internal", `~/easycadcam/internal/` (#j51), at the same paths as
every notes tree (`guide/...`, `LAYER/...`, #j52).  The
program writes them: each run replaces what the last one wrote.  An
issue on a file that is not a page goes on its item's page, naming
the file; one in a layer other than the user's own names that layer.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import books
from .doc_contents import README
from .layers import Layer, LayerKind
from .nags import contents_nags
from .notes import (
    GUIDE_KEY,
    Note,
    issues_trees,
    notes_text,
    read_notes,
    severity_tree,
)
from .overlay.checks import (
    Check,
    Issue,
    Severity,
    check_layers,
)


# Function `node_page()`:
def node_page(layer: Layer, relative: PurePosixPath) -> tuple[str, str]:
    """Return the page key an issue's node is noted at, and what to
    put before its text (the file it is on, when not its page).

    Arguments:
    * `layer` (`Layer`): The issue's layer.
    * `relative` (`PurePosixPath`): The node, inside the layer.

    Returns:
    * (`tuple[str, str]`): The key (`garage/tools/README.md`) and the
      text's start.
    """
    # A notes layer's paths are page keys already.
    if layer.kind == LayerKind.NOTES:
        return relative.as_posix(), ""

    # A directory's page is its `README.md`; another file's, its
    # item's.
    page: PurePosixPath = relative / README
    before: str = ""
    path: Path = layer.root / relative
    if relative.suffix == ".md" and not path.is_dir():
        page = relative
    elif not path.is_dir():
        page = relative.parent / README
        before = f"`{relative.name}`: "
    page = PurePosixPath(page.as_posix().removeprefix("./"))

    # The Guide's pages, or a shop's.
    if layer.root.resolve() == books.DOCS.resolve():
        return f"{GUIDE_KEY}/{page.as_posix()}", before
    return f"{layer.root.name}/{page.as_posix()}", before  # (#j52)


# Function `issue_notes()`:
def issue_notes(
    issues: Sequence[Issue], layers: Sequence[Layer]
) -> dict[Severity, dict[str, list[Note]]]:
    """Return the issues as node notes, by severity and page key.

    Arguments:
    * `issues` (`Sequence[Issue]`): What the checker found.
    * `layers` (`Sequence[Layer]`): The layers checked (a layer that
      is not the user's is named in its issues' text).

    Returns:
    * (`dict[Severity, dict[str, list[Note]]]`): The notes.
    """
    by_name: dict[str, Layer] = {layer.name: layer for layer in layers}
    found: dict[Severity, dict[str, list[Note]]] = {
        severity: {} for severity in Severity
    }
    issue: Issue
    for issue in issues:
        layer: Layer | None = by_name.get(issue.layer)
        if layer is None:
            continue
        key: str
        before: str
        key, before = node_page(layer, issue.path)
        where: str = "" if layer.writable else f"In {layer.name}: "
        found[issue.severity].setdefault(key, []).append(
            Note(key, "", "", "", "", f"{where}{before}{issue.text}", True)
        )
    return found


# Function `write_issues()`:
def write_issues(
    home: Path, issues: Sequence[Issue], layers: Sequence[Layer]
) -> list[Path]:
    """Write the issues layers, replacing what was there: a file
    changed only when its text does, one no longer needed removed,
    with the directories left empty.

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.
    * `issues` (`Sequence[Issue]`): What the checker found.
    * `layers` (`Sequence[Layer]`): The layers checked.

    Returns:
    * (`list[Path]`): The files written or removed.

    Raises:
    * `OSError`: If one can not be written or removed.
    """
    noted: dict[Severity, dict[str, list[Note]]] = issue_notes(issues, layers)
    touched: list[Path] = []
    severity: Severity
    for severity in Severity:
        tree: Path = severity_tree(home, severity)
        wanted: dict[Path, str] = {
            tree / key: notes_text(kept)
            for key, kept in noted[severity].items()
        }

        # The new and changed, then the gone.
        path: Path
        text: str
        for path, text in wanted.items():
            if path.is_file() and path.read_text(encoding="utf-8") == text:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            touched.append(path)
        if not tree.is_dir():
            continue
        for path in sorted(tree.rglob("*.md")):
            if path not in wanted:
                path.unlink()
                touched.append(path)
        for path in sorted(tree.rglob("*"), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    return touched


# Function `broken()`:
def broken(home: Path) -> str:
    """Return why the issues layers can not be read, for the top line
    (`T.d~8` #i21).

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`str`): Why not, or `""` when they read.
    """
    name: str
    tree: Path
    for name, tree in issues_trees(home):
        try:
            read_notes(tree)
        except (OSError, UnicodeDecodeError) as error:
            return f"The {name} issues can not be read: {error}"
    return ""


# Class `Checker`:
@dataclass(slots=True)
class Checker:
    """Runs the checks and writes the issues layers, checking a read
    only layer once (it never changes while the program runs).

    Constructor:
    * `Checker(home, hooks)`

    Attributes:
    * `home` (`Path`): The user's `~/easycadcam`.
    * `hooks` (`Sequence[Check]`): The checks special to the trees.
    * `kept` (`dict[Path, list[Issue]]`): Each read only layer's
      issues, by its root.
    * `last` (`list[Issue]`): What the last run found.
    """

    # Constructor arguments:
    home: Path = field(init=True)
    hooks: Sequence[Check] = field(init=True)

    # Remaining attributes (alphabetized):
    kept: dict[Path, list[Issue]] = field(init=False, default_factory=dict)
    last: list[Issue] = field(init=False, default_factory=list)

    def run(self, layers: Sequence[Layer]) -> str:
        """Check the layers and write the issues layers.

        Arguments:
        * `layers` (`Sequence[Layer]`): Every layer, highest first.

        Returns:
        * (`str`): A problem for the top line, or `""`.
        """
        found: list[Issue] = []
        layer: Layer
        for layer in layers:
            if layer.writable or layer.root not in self.kept:
                mine: list[Issue] = check_layers(layers, self.hooks, [layer])
                if not layer.writable:
                    self.kept[layer.root] = mine
                found.extend(mine)
            else:
                found.extend(self.kept[layer.root])

            # What its owner is asked to write changes as they write
            # it, in a shipped guide too (`T.d~3` #u94).
            found.extend(contents_nags(layer))
        self.last = sorted(found)
        try:
            write_issues(self.home, self.last, layers)
        except OSError as error:
            return f"The issues could not be written: {error}"
        return broken(self.home)

    def forget(self, root: Path) -> None:
        """Check a read only layer again at the next run (a source
        followed and fetched again, `T.d~8` #i04).

        Arguments:
        * `root` (`Path`): The layer's root.
        """
        self.kept.pop(root, None)
