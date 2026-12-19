"""Keep links between sources short in one's files and long in git
(`T.d~3` #S6).

Git runs this on each page (`.gitattributes`, `filter=links`): on its
way into a commit (`clean`) its short links are made long, so that they
work on GitHub; on a checkout (`smudge`) they are made short again, as
they are written (`neighbor_links`).

```
python3 -m layeredtree.link_filter clean|smudge PAGE < FROM > TO
python3 -m layeredtree.link_filter check
python3 -m layeredtree.link_filter shorten
```

`git_hooks/setup_clone.sh` turns the filter on, per clone as git asks,
and makes the pages already checked out short (`shorten`).  A clone
without it commits short links, broken on GitHub: `check`, run before
each commit, finds them.  A page that can not be read is passed on as
it is.  Only the standard library is used: git starts this per page.
"""

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from .neighbor_links import lengthen, neighbors_of, shorten

# What `check` says to do.
TURN_ON: str = (
    "Turn on the links' filter (`sh git_hooks/setup_clone.sh SIDE PORT`),"
    " then `git add --renormalize` them."
)


# Function `converted()`:
def converted(way: str, page: Path, data: bytes) -> bytes:
    """Return a page's contents on their way into git, or out of it.

    Arguments:
    * `way` (`str`): `clean` (into git) or `smudge` (out of it).
    * `page` (`Path`): The page, from the repository's top.
    * `data` (`bytes`): Its contents.

    Returns:
    * (`bytes`): The contents, the links changed; as they were when
      they are not UTF-8.
    """
    try:
        text: str = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    change = lengthen if way == "clean" else shorten
    return change(text, neighbors_of(page)).encode("utf-8")


# Function `tracked()`:
def tracked(top: Path) -> list[Path]:
    """Return the pages git keeps whose source has neighbors.

    Arguments:
    * `top` (`Path`): A directory of the checkout.

    Returns:
    * (`list[Path]`): The pages, below `top`, that are there.
    """
    listed: str = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=top,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    pages: list[Path] = [top / name for name in listed.split("\0") if name]
    return [page for page in pages if page.is_file() and neighbors_of(page)]


# Function `short_in_git()`:
def short_in_git(top: Path, revision: str = "") -> list[str]:
    """Return the pages git holds with short links.

    Arguments:
    * `top` (`Path`): A directory of the checkout.
    * `revision` (`str`): The commit; "" for what is staged.

    Returns:
    * (`list[str]`): The pages, from `top`.
    """
    found: list[str] = []
    page: Path
    for page in tracked(top):
        name: str = page.relative_to(top).as_posix()
        held: subprocess.CompletedProcess[bytes] = subprocess.run(
            ["git", "show", f"{revision}:./{name}"],
            cwd=top,
            check=False,
            capture_output=True,
        )
        if held.returncode == 0 and held.stdout != converted(
            "clean", page, held.stdout
        ):
            found.append(name)
    return found


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Convert a page, check the staged pages, or make them short.

    Arguments:
    * `arguments` (`Sequence[str]`): The command line's words.

    Returns:
    * (`int`): 0 when done, 1 when `check` finds a page, 2 for a
      command line that is wrong.
    """
    match list(arguments):
        case [("clean" | "smudge") as way, name]:
            data: bytes = sys.stdin.buffer.read()
            sys.stdout.buffer.write(converted(way, Path(name), data))
            return 0
        case ["check"]:
            found: list[str] = short_in_git(Path.cwd())
            for name in found:
                print(f"{name}: short links, broken on GitHub")
            if found:
                print(TURN_ON, file=sys.stderr)
            return 1 if found else 0
        case ["shorten"]:
            page: Path
            for page in tracked(Path.cwd()):
                old: bytes = page.read_bytes()
                new: bytes = converted("smudge", page, old)
                if new != old:
                    page.write_bytes(new)
            return 0
        case _:
            print(__doc__, file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
