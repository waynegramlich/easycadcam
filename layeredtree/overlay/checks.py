"""Consistency checks over layers (`T.d~8` #i01-#i14, #S1).

A check reports only, never fixes (#i06).  Each issue is on one node
(a path inside a layer) and is "Important" or "Other" (#i13, #i14).
The checks here know nothing of shops: names, paths, backups.  What
is special to a kind of tree comes in as hooks (#i25), each a
function from a layer (and every layer, for checks across them) to
its issues.
"""

import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath

from ..layers import (
    PATH_LIMIT,
    Layer,
    SourceFile,
    SourceFileError,
    incompatible,
    name_problem,
    read_source_file,
)
from ..overrides import override


# Class `Severity`:
class Severity(StrEnum):
    """How much an issue matters (#i13, #i14).

    Attributes:
    * `IMPORTANT`: Something is unreadable, refused or lost.
    * `OTHER`: Something to tidy.
    * `INTERNAL`: Something for the developers (a page not written
      yet), not a mark of trouble (`T.d~8` #j51).
    """

    IMPORTANT = "Important"
    OTHER = "Other"
    INTERNAL = "Internal"


# Class `Issue`:
@dataclass(frozen=True, slots=True, order=True)
class Issue:
    """One problem found, on one node.

    Constructor:
    * `Issue(layer, path, severity, text, nag)`

    Attributes:
    * `layer` (`str`): The layer's name.
    * `path` (`PurePosixPath`): The node, inside the layer (`.` for
      its root).
    * `severity` (`Severity`): Important or Other.
    * `text` (`str`): What is wrong, as a sentence.
    * `nag` (`bool`): True for a page its collection's `[contents]`
      asks to be told of: marked in the tree even while its
      severity's layer is off (`T.d~3` #u95).
    """

    # Constructor arguments:
    layer: str = field(init=True)
    path: PurePosixPath = field(init=True)
    severity: Severity = field(init=True)
    text: str = field(init=True)
    nag: bool = field(init=True, default=False)

    @override
    def __str__(self) -> str:
        """Return it as one line: `LAYER:PATH: Severity: text`.

        Returns:
        * (`str`): The line.
        """
        return f"{self.layer}:{self.path}: {self.severity}: {self.text}"


# Class `Report`:
@dataclass(slots=True)
class Report:
    """The issues one check finds in one layer.

    Constructor:
    * `Report(layer)`

    Attributes:
    * `layer` (`Layer`): The layer checked.
    * `issues` (`list[Issue]`): What was found, in order.
    """

    # Constructor arguments:
    layer: Layer = field(init=True)

    # Remaining attributes (alphabetized):
    issues: list[Issue] = field(init=False, default_factory=list)

    def important(self, path: PurePosixPath, text: str) -> None:
        """Add an Important issue.

        Arguments:
        * `path` (`PurePosixPath`): The node, inside the layer.
        * `text` (`str`): What is wrong.
        """
        self.issues.append(
            Issue(self.layer.name, path, Severity.IMPORTANT, text)
        )

    def other(self, path: PurePosixPath, text: str) -> None:
        """Add an Other issue.

        Arguments:
        * `path` (`PurePosixPath`): The node, inside the layer.
        * `text` (`str`): What is wrong.
        """
        self.issues.append(Issue(self.layer.name, path, Severity.OTHER, text))

    def internal(self, path: PurePosixPath, text: str) -> None:
        """Add an Internal issue (`T.d~8` #j51).

        Arguments:
        * `path` (`PurePosixPath`): The node, inside the layer.
        * `text` (`str`): What is wrong.
        """
        self.issues.append(
            Issue(self.layer.name, path, Severity.INTERNAL, text)
        )


# A hook: a layer and every layer checked to its issues.
Check = Callable[[Layer, Sequence[Layer]], list[Issue]]


# Function `skipped()`:
def skipped(relative: PurePosixPath) -> bool:
    """Return whether a path is never checked: hidden, or Python's.

    Arguments:
    * `relative` (`PurePosixPath`): A path inside a layer.

    Returns:
    * (`bool`): True for one under a `.` name or `__pycache__`.
    """
    return any(
        part.startswith(".") or part == "__pycache__"
        for part in relative.parts
    )


# Function `walk()`:
def walk(layer: Layer) -> Iterator[PurePosixPath]:
    """Yield a layer's files and directories, relative to its root, in
    a stable order, leaving out those `skipped()`.

    Arguments:
    * `layer` (`Layer`): The layer.

    Yields:
    * (`PurePosixPath`): Each path inside it.
    """
    if not layer.root.is_dir():
        return
    path: Path
    for path in sorted(layer.root.rglob("*"), key=Path.as_posix):
        relative: PurePosixPath = PurePosixPath(
            path.relative_to(layer.root).as_posix()
        )
        if not skipped(relative):
            yield relative


# Function `is_backup()`:
def is_backup(name: str) -> bool:
    """Return whether a name is an editor's backup or autosave.

    Arguments:
    * `name` (`str`): A file's name.

    Returns:
    * (`bool`): True for `NAME~` and `#NAME#`.
    """
    return name.endswith("~") or (
        len(name) > 1 and name.startswith("#") and name.endswith("#")
    )


# Function `name_checks()`:
def name_checks(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check every name and path in a layer: Windows' rules and
    names differing only in case are Important (#h41, #h47); long
    paths and backups are Other.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    seen: dict[str, PurePosixPath] = {}
    relative: PurePosixPath
    for relative in walk(layer):
        # The name itself, then the whole path.
        problem: str = name_problem(relative.name)
        if problem:
            report.important(
                relative,
                f"Bad name: {problem}.",
            )
        if len(relative.as_posix()) > PATH_LIMIT:
            report.other(
                relative,
                f"The path is longer than {PATH_LIMIT} characters.",
            )

        # Names differing only in case are one name.
        folded: str = relative.as_posix().casefold()
        other: PurePosixPath | None = seen.get(folded)
        if other is not None:
            report.important(
                relative,
                f"Duplicate name: `{other.name}` differs only in case.",
            )
        seen.setdefault(folded, relative)

        # Editors' leftovers.
        if is_backup(relative.name):
            report.other(
                relative,
                "An editor's backup file.",
            )
    return report.issues


# A node's diagrams' directory, a diagram's suffix and a drawing's: as
# `drawing.diagram_file`'s, which needs the application at import
# (`test_checks` keeps them the same).
DIAGRAMS: str = "_diagrams"
DIAGRAM_SUFFIX: str = ".diagram.toml"
DRAWING_SUFFIX: str = ".svg"


# Function `diagram_checks()`:
def diagram_checks(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that every diagram's drawing is shown by a page: an `.svg`
    is seen only through a `.md` referencing it (`T.ge~4` #m84), so a
    `_diagrams/NAME.diagram.toml` whose `NAME.svg` no `.md` beside
    `_diagrams/` names is Other (#s45a).

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    pages: dict[PurePosixPath, str] = {}
    relative: PurePosixPath
    for relative in walk(layer):
        # Only a diagram in a `_diagrams/` directory.
        if relative.parent.name != DIAGRAMS or not relative.name.endswith(
            DIAGRAM_SUFFIX
        ):
            continue

        # The pages of the node holding `_diagrams/`, read once.
        node: PurePosixPath = relative.parent.parent
        if node not in pages:
            pages[node] = "\n".join(
                page.read_text(encoding="utf-8", errors="replace")
                for page in sorted((layer.root / node).glob("*.md"))
                if page.is_file()
            )
        name: str = relative.name.removesuffix(DIAGRAM_SUFFIX)
        shown: str = name + DRAWING_SUFFIX
        if not re.search(rf"[(\"]{re.escape(shown)}[)\"]", pages[node]):
            report.other(
                relative,
                f"Unshown diagram: no page beside `{DIAGRAMS}/` shows "
                f"it (`![text]({shown})`).",
            )
    return report.issues


# Function `source_checks()`:
def source_checks(flavors: tuple[str, ...]) -> Check:
    """Return the check of what a source's `SOURCE.toml` says of it
    (`T.was~7` #w33, #w44): one that can not be read, or of a flavor
    this program does not read, is Important.  None is fine: the
    application's own tree.

    Arguments:
    * `flavors` (`tuple[str, ...]`): The application's own flavors.

    Returns:
    * (`Check`): The check.
    """

    def check(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
        """Check one source's `SOURCE.toml`."""
        report: Report = Report(layer)
        try:
            about: SourceFile | None = read_source_file(layer.root)
        except SourceFileError as error:
            report.important(PurePosixPath("."), f"Unreadable source: {error}")
            return report.issues
        if about is not None:
            why: str = incompatible(about, flavors)
            if why:
                report.important(
                    PurePosixPath("."), f"Incompatible source: {why}."
                )
        return report.issues

    return check


# The checks every layer gets.
GENERIC: tuple[Check, ...] = (name_checks, diagram_checks)


# Function `check_layers()`:
def check_layers(
    layers: Sequence[Layer],
    hooks: Sequence[Check] = (),
    checked: Sequence[Layer] | None = None,
) -> list[Issue]:
    """Check layers with the generic checks and the hooks given.

    Arguments:
    * `layers` (`Sequence[Layer]`): Every layer, highest first (the
      checks across layers see them all).
    * `hooks` (`Sequence[Check]`): The checks special to the trees.
    * `checked` (`Sequence[Layer] | None`): The layers to check;
      `None` for all of them.

    Returns:
    * (`list[Issue]`): Every issue, sorted by layer, path, severity.
    """
    issues: set[Issue] = set()
    layer: Layer
    check: Check
    for layer in layers if checked is None else checked:
        for check in (*GENERIC, *hooks):
            issues.update(check(layer, layers))
    return sorted(issues)
