"""What a collection's owner is told is missing from its pages
(`T.d~3` #u93-#u99).

The `[contents]` table of a collection's top `SCHEMA.toml`
(`schema.Contents`) asks for these, each an Other issue:

* `nag_unlinked`: a child its directory's `README.md` never links to
  in its own words (the generated table of contents does not count).
* `nag_missing_readme`: a directory with pages but no `README.md`.
* `nag_stub`: a page with a title and nothing else by hand.

Only who can mend a collection is told: one that may not be changed
here (installed, followed, never pushed) gives none (#u94,
`Application.read_only()`).  No Qt here.
"""

from pathlib import Path, PurePosixPath

from . import application
from .dir_order import pages
from .doc_contents import README, is_page, unlinked
from .layers import Layer, LayerKind
from .overlay.checks import Issue, Severity
from .page_states import is_written
from .schema import SCHEMA_FILE, Contents, Schema, contents_of, schema_of


# Function `readme_nags()`:
def readme_nags(directory: Path, contents: Contents) -> list[tuple[Path, str]]:
    """Return what is missing from one directory's own page.

    Arguments:
    * `directory` (`Path`): The directory, one with pages.
    * `contents` (`Contents`): What is asked for.

    Returns:
    * (`list[tuple[Path, str]]`): Each node, and what is wrong.
    """
    readme: Path = directory / README
    if not readme.is_file():
        if not contents.nag_missing_readme:
            return []
        return [(directory, f"No page: `{README}` is missing.")]
    if not contents.nag_unlinked:
        return []
    text: str = readme.read_text(encoding="utf-8", errors="replace")
    return [
        (
            readme,
            f"Not linked: this page never links to `{name}`.",
        )
        for name in (
            child.relative_to(directory).as_posix()
            for child in unlinked(readme, text, directory)
        )
    ]


# Function `contents_nags()`:
def contents_nags(layer: Layer) -> list[Issue]:
    """Return what a collection's pages lack, as its `[contents]`
    asks.

    Arguments:
    * `layer` (`Layer`): The collection.

    Returns:
    * (`list[Issue]`): What was found; none for notes, or for a
      collection that may not be changed here.
    """
    contents: Contents = contents_of(layer.root)
    if (
        layer.kind != LayerKind.SHOP
        or not contents.enable
        or application.current().read_only(layer.root)
    ):
        return []

    # Each directory of pages, the top included.
    found: list[tuple[Path, str]] = []
    every: list[Path] = pages(layer.root)
    directories: set[Path] = {
        parent
        for page in every
        for parent in page.parents
        if parent == layer.root or layer.root in parent.parents
    }
    directory: Path
    for directory in sorted(directories):
        found += readme_nags(directory, contents)

        # Only the top's `[contents]` counts, for now (#u97).
        schema: Schema | None = schema_of(directory)
        if directory != layer.root and schema and schema.contents:
            found.append(
                (
                    directory,
                    f"`[contents]` in its `{SCHEMA_FILE}` is ignored: "
                    + "only the collection's top directory's counts.",
                )
            )

    # The pages with nothing but a title.
    if contents.nag_stub:
        found += [
            (page, "Nothing written yet: the page has only a title.")
            for page in every
            if (page.name == README or is_page(page))
            and not is_written(
                page.read_text(encoding="utf-8", errors="replace")
            )
        ]
    return [
        Issue(
            layer.name,
            PurePosixPath(path.relative_to(layer.root).as_posix()),
            Severity.OTHER,
            text,
            nag=True,
        )
        for path, text in found
    ]
