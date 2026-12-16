"""A page's diagrams as `<picture>` blocks (`T.ge~4` #s36, #s37,
#u35), no Qt.

A page shows a diagram's drawing as `![LABEL](NAME.svg)`.  Every
diagram, `_diagrams/NAME.diagram.toml` beside the page, has a light
and a dark drawing, so each pass (the GUI's after a save, and
`docs_html` in the `pre-commit` hook, #u35b) rewrites the image, when
it is a paragraph of its own, as a block that a browser and GitHub
show in the reader's scheme:

```html
<picture>
<!-- Written from ![LABEL](NAME.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="NAME.dark.svg">
<img alt="LABEL" src="NAME.svg">
</picture>
```

and turns the block back into `![LABEL](NAME.svg)` once the diagram
is gone.  Only `alt=` is edited by hand (the documentation rules'
exception to "no HTML"), as the comment says (#u35c).
"""

import html
import re
from collections.abc import Callable
from pathlib import Path

from .doc_check import PICTURE_BLOCK
from .drawing.diagram_file import (
    DIAGRAMS,
    SUFFIX,
    diagram_from_text,
)
from .drawing.geometry_file import GeometryError

# An image alone in its paragraph: its label (on one line or more) and
# its drawing's name.
IMAGE: re.Pattern[str] = re.compile(
    r"\A!\[(?P<label>[^\]]*)\]\((?P<name>[A-Za-z0-9_.-]+)\.svg\)\Z"
)

# A `<picture>` block as `picture_block()` writes it, alone (the page
# checker allows it, `doc_check.PICTURE_BLOCK`).
PICTURE: re.Pattern[str] = re.compile(
    r"\A" + PICTURE_BLOCK.pattern.removeprefix("^").removesuffix("$") + r"\Z"
)

# A fenced code block's fence: nothing inside one is rewritten.
FENCE: re.Pattern[str] = re.compile(r"^ {0,3}(```|~~~)")


# Function `picture_block()`:
def picture_block(label: str, name: str) -> str:
    """Return the `<picture>` block showing a drawing in the reader's
    scheme (`T.ge~4` #s36).

    Arguments:
    * `label` (`str`): The image's label (its `alt=`).
    * `name` (`str`): The drawing's name, without `.svg`.

    Returns:
    * (`str`): The block, five lines.
    """
    alt: str = html.escape(" ".join(label.split()), quote=True)
    return (
        "<picture>\n"
        f'<!-- Written from ![LABEL]({name}.svg): edit only alt="..." -->\n'
        '<source media="(prefers-color-scheme: dark)"'
        f' srcset="{name}.dark.svg">\n'
        f'<img alt="{alt}" src="{name}.svg">\n'
        "</picture>"
    )


# Function `dark_images()`:
def dark_images(directory: Path) -> Callable[[str], bool]:
    """Return a test of whether a drawing beside a page has a dark
    one: its diagram is in `_diagrams/` and can be read (`T.ge~4`
    #u35: every diagram has both).

    Arguments:
    * `directory` (`Path`): The page's directory.

    Returns:
    * (`Callable[[str], bool]`): Given a drawing's name (without
      `.svg`), True when it has a diagram; False for none, or one
      that can not be read.
    """
    known: dict[str, bool] = {}

    def has_dark(name: str) -> bool:
        """Tell whether a drawing has a diagram, and so a dark one."""
        if name not in known:
            source: Path = directory / DIAGRAMS / f"{name}{SUFFIX}"
            try:
                diagram_from_text(
                    source.read_text(encoding="utf-8"), str(source)
                )
                known[name] = True
            except (OSError, UnicodeDecodeError, GeometryError):
                known[name] = False
        return known[name]

    return has_dark


# Function `with_pictures()`:
def with_pictures(markdown: str, has_dark: Callable[[str], bool]) -> str:
    """Return a page with each image whose drawing has a dark one (a
    diagram) as a `<picture>` block, and each block whose drawing no
    longer has one as an image again (`T.ge~4` #s36, #u35).  Only a
    paragraph that is the image (or the block) alone is touched; code
    blocks never.

    Arguments:
    * `markdown` (`str`): The page.
    * `has_dark` (`Callable[[str], bool]`): Whether a drawing (its
      name, without `.svg`) has a dark one (`dark_images()`).

    Returns:
    * (`str`): The page, the same text when nothing changes.
    """
    # Paragraphs: runs of lines between blank lines, outside fences.
    lines: list[str] = markdown.split("\n")
    out: list[str] = []
    run: list[str] = []
    fenced: str = ""

    def flush() -> None:
        """Write the paragraph gathered, rewritten if it is one."""
        if run:
            out.extend(rewritten("\n".join(run), has_dark).split("\n"))
            run.clear()

    line: str
    for line in lines:
        fence: re.Match[str] | None = FENCE.match(line)
        if fenced:
            out.append(line)
            if fence is not None and fence.group(1) == fenced:
                fenced = ""
        elif fence is not None:
            flush()
            fenced = fence.group(1)
            out.append(line)
        elif not line.strip():
            flush()
            out.append(line)
        else:
            run.append(line)
    flush()
    return "\n".join(out)


# Function `scheme_images()`:
def scheme_images(markdown: str, dark: bool) -> str:
    """Return a page with each `<picture>` block as the one image of a
    scheme, for a reader that shows no `<picture>` (the GUI's Preview,
    `T.ge~4` #s38).

    Arguments:
    * `markdown` (`str`): The page.
    * `dark` (`bool`): True for the dark drawings.

    Returns:
    * (`str`): The page, each block an image.
    """

    def image(block: re.Match[str]) -> str:
        """Return one block's image."""
        label: str = html.unescape(block["label"])
        name: str = block["dark"] + ".dark" if dark else block["name"]
        return f"![{label}]({name}.svg)"

    return PICTURE_BLOCK.sub(image, markdown)


# An image on a page, by its drawing's name beside the page.
IMAGE_LINK: re.Pattern[str] = re.compile(
    r"!\[[^\]]*\]\((?P<name>[A-Za-z0-9_.-]+)\.svg\)"
)


# Function `missing_diagrams()`:
def missing_diagrams(page: Path, markdown: str) -> list[str]:
    """Return the drawings a page shows that are neither there nor
    drawn by a diagram (`T.ge~4` #s45c): `![LABEL](NAME.svg)` with no
    `NAME.svg` and no `_diagrams/NAME.diagram.toml` beside the page.

    Arguments:
    * `page` (`Path`): The page.
    * `markdown` (`str`): Its text.

    Returns:
    * (`list[str]`): Their names, without `.svg`, in page order, once
      each.
    """
    found: list[str] = []
    image: re.Match[str]
    for image in IMAGE_LINK.finditer(markdown):
        name: str = image["name"].removesuffix(".dark")
        if (
            name not in found
            and not (page.parent / f"{name}.svg").exists()
            and not (page.parent / DIAGRAMS / f"{name}{SUFFIX}").exists()
        ):
            found.append(name)
    return found


# Function `owning_page()`:
def owning_page(diagram: Path) -> Path | None:
    """Return the page a diagram belongs to (`T.ge~4` #u16b): in the
    directory holding its `_diagrams/`, the first page (by name,
    `README.md` first) showing its drawing, else that directory's
    `README.md`.

    Arguments:
    * `diagram` (`Path`): The `NAME.diagram.toml`.

    Returns:
    * (`Path | None`): The page; `None` for a diagram outside
      `_diagrams/`, or a directory with no page.
    """
    if diagram.parent.name != DIAGRAMS:
        return None
    place: Path = diagram.parent.parent
    name: str = diagram.name.removesuffix(SUFFIX)
    shown: re.Pattern[str] = re.compile(
        rf"[(\"]{re.escape(name)}(\.dark)?\.svg[)\"]"
    )
    readme: Path = place / "README.md"
    pages: list[Path] = sorted(
        place.glob("*.md"), key=lambda page: (page != readme, page.name)
    )
    page: Path
    for page in pages:
        try:
            if shown.search(page.read_text(encoding="utf-8")):
                return page
        except (OSError, UnicodeDecodeError):
            continue
    return readme if readme.is_file() else None


# Function `rewritten()`:
def rewritten(paragraph: str, has_dark: Callable[[str], bool]) -> str:
    """Return a paragraph as `with_pictures()` writes it.

    Arguments:
    * `paragraph` (`str`): The paragraph, its lines joined.
    * `has_dark` (`Callable[[str], bool]`): As `with_pictures()`'s.

    Returns:
    * (`str`): The paragraph, rewritten or as it was.
    """
    image: re.Match[str] | None = IMAGE.match(paragraph)
    if image is not None and has_dark(image["name"]):
        return picture_block(image["label"], image["name"])
    block: re.Match[str] | None = PICTURE.match(paragraph)
    if (
        block is not None
        and block["dark"] == block["name"]
        and not has_dark(block["name"])
    ):
        label: str = html.unescape(block["label"])
        return f"![{label}]({block['name']}.svg)"
    return paragraph
