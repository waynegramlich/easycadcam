"""The drawing editors' tab order and last tab, kept between runs per
user and per editor kind (`T.ge~4` #q63, #q73).

One file, `editor_tabs.toml` in the clone's state directory:

```toml
format = "1.0"

[diagram]
order = ["Draw", "Most Common", "View"]
focus = "Draw"
```

The suites set `FILE` to `None` (`tests/__init__.py`), so that no test
writes the user's state; nothing is then read or written.
"""

import tomllib
from pathlib import Path

from .home import STATE_DIRECTORY

# The file kept, or `None` to keep nothing (the suites).
FILE: Path | None = STATE_DIRECTORY / "editor_tabs.toml"


# Function `read_all()`:
def read_all(path: Path) -> dict[str, tuple[list[str], str]]:
    """Return every kind's kept order and focus from a file; a
    missing or broken file, or a broken entry, is nothing kept.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`dict[str, tuple[list[str], str]]`): Each kind's order and
      focus.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}
    found: dict[str, tuple[list[str], str]] = {}
    kind: str
    entry: object
    for kind, entry in data.items():
        if not isinstance(entry, dict):
            continue
        order: object = entry.get("order", [])
        focus: object = entry.get("focus", "")
        if isinstance(order, list) and isinstance(focus, str):
            found[kind] = ([str(name) for name in order], focus)
    return found


# Function `kept()`:
def kept(kind: str) -> tuple[list[str], str]:
    """Return an editor kind's kept order and focus.

    Arguments:
    * `kind` (`str`): The editor kind (`diagram`, `mechdraw`).

    Returns:
    * (`tuple[list[str], str]`): Its order and focus; empty for none.
    """
    if FILE is None:
        return [], ""
    return read_all(FILE).get(kind, ([], ""))


# Function `keep()`:
def keep(kind: str, order: list[str], focus: str) -> None:
    """Keep an editor kind's order and focus, the other kinds' left
    as they are.  An unwritable file keeps nothing, quietly: losing an
    order is not worth a message.

    Arguments:
    * `kind` (`str`): The editor kind.
    * `order` (`list[str]`): Its tabs, in order.
    * `focus` (`str`): Its focused tab.
    """
    if FILE is None:
        return
    every: dict[str, tuple[list[str], str]] = read_all(FILE)
    every[kind] = (list(order), focus)
    lines: list[str] = ['format = "1.0"']
    name: str
    for name in sorted(every):
        names: str = ", ".join(_quoted(tab) for tab in every[name][0])
        lines += [
            "",
            f"[{_quoted(name)}]",
            f"order = [{names}]",
            f"focus = {_quoted(every[name][1])}",
        ]
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        return


# Function `_quoted()`:
def _quoted(text: str) -> str:
    """Return a TOML basic string holding a text.

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`str`): It, quoted and escaped.
    """
    escaped: str = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
