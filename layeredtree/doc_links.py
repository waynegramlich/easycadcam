"""The links of a Markdown page, found and rewritten (`T.ge~4` #o25).

A page is written with relative links only (no repository URL in a
hand-written document, #o08).  Its copies elsewhere rewrite them: the
GitHub copy at the top of the repository (relative from there), and
the PyPI copy of a release (complete URLs to the release's tag).

A link may go up, but never above the repository's top (#o09a).
"""

import posixpath
import re
from collections.abc import Callable

# A Markdown link or image: `[text](target)` or `![text](target)`,
# with an optional title.  Code spans are not told apart: the pages
# rewritten are short front pages.
LINK: re.Pattern[str] = re.compile(
    r"(?P<bang>!?)(?P<text>\[[^\]]*\])\((?P<target>[^)\s]+)"
    r"(?P<title>\s+\"[^\"]*\")?\)"
)

# A target with a scheme (`https:`, `mailto:`) is left alone.
SCHEME: re.Pattern[str] = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


# Function `is_relative()`:
def is_relative(target: str) -> bool:
    """Tell whether a link's target is a relative path to a file.

    Arguments:
    * `target` (`str`):
      The target, as written.

    Returns:
    * (`bool`): False for a URL, an anchor alone, or a path from `/`.
    """
    return not (SCHEME.match(target) or target.startswith(("#", "/")))


# Function `from_top()`:
def from_top(directory: str, target: str) -> str:
    """Return a relative target as a path from the repository's top.

    Arguments:
    * `directory` (`str`):
      The page's directory, from the top (`""` for the top itself).
    * `target` (`str`):
      The relative target, perhaps with a `#fragment`.

    Returns:
    * (`str`): The path from the top, its fragment kept.

    Raises:
    * `ValueError`: when it goes above the top.
    """
    path: str
    _hash: str
    fragment: str
    path, _hash, fragment = target.partition("#")
    joined: str = posixpath.normpath(posixpath.join(directory, path))
    if joined == ".." or joined.startswith("../"):
        raise ValueError(f"`{target}` goes above the repository's top")
    return joined + (f"#{fragment}" if fragment else "")


# Function `rewrite()`:
def rewrite(
    text: str, change: Callable[[str, bool], str]
) -> tuple[str, list[str]]:
    """Rewrite every relative link of a page.

    Arguments:
    * `text` (`str`):
      The page.
    * `change` (`Callable[[str, bool], str]`):
      Gives the new target for a relative one, told whether it is an
      image's.

    Returns:
    * (`tuple[str, list[str]]`): The page rewritten, and the relative
      targets found, in order.
    """
    found: list[str] = []

    # Each link is replaced in place, the rest kept as written.
    def replace(match: re.Match[str]) -> str:
        target: str = match["target"]
        if not is_relative(target):
            return match[0]
        found.append(target)
        new: str = change(target, bool(match["bang"]))
        return f"{match['bang']}{match['text']}({new}{match['title'] or ''})"

    return LINK.sub(replace, text), found
