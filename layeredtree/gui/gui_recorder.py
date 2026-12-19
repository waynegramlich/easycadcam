"""Record what a person does with the GUI's windows, tabs and handles,
as the MCP calls that do the same, so that it can be replayed
(`T.g~6` #b94).

Every run of the GUI shown on screen records into
`/tmp/easycadcam_YYYY-MM-DD_HH:MM.rec` (the user's choice: a bug is
seldom planned).  The file is TOML: the layout the GUI started from,
then one `[[steps]]` table per action, written once Qt has settled,
with the time, the MCP call and its arguments, and the places where
the tabs and their regions then disagree (`measure.problems()`).

To replay one: start the GUI with the recorded layout (`python3 -m
layeredtree.gui.gui_recorder layout FILE HOME` puts it in a scratch
home), then call `replay file=FILE` over MCP.
"""

from __future__ import annotations

import json
import sys
import time
import tomllib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QTimer  # noqa: E402

from .. import identity  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# Where recordings go, and how they are named.
RECORDINGS: Path = Path("/tmp")
NAME_FORMAT: str = f"{APP}_%Y-%m-%d_%H:%M.rec"

# The file's own version: 2 since views became lists of filters
# (`T.g~6` #S5, #k65): the view calls of 1 are gone; 3 since a drawing
# editor's drags are `gesture` steps, named by their parts and the
# editor's tree path (`T.ge~4` #u38g-k, #u43b).
FORMAT: int = 3

# How long Qt must be quiet before a step is written (a handle's or
# a window edge's drag is one step, however many moves it takes).
QUIET_MS: int = 300


class Call(StrEnum):
    """The MCP calls a recording holds (`window_exposed.py`, and the
    drawing editors' in `editor_exposed.py`, `T.ge~4` #u34)."""

    DOC_PAGE = "doc_page"
    EDITOR_BUTTON = "button"
    EDITOR_GESTURE = "gesture"
    EDITOR_LABEL = "label"
    EDITOR_MOUSE = "editor_mouse"
    EDITOR_TAB = "editor_tab"
    EDITOR_TAB_CHOOSE = "editor_tab_choose"
    EDITOR_TAB_MOVE = "editor_tab_move"
    EDITOR_VIEW = "editor_view"
    EDITOR_WHEEL = "editor_wheel"
    PREVIEW_BUTTON = "preview_button"
    TOP_BUTTON = "top_button"
    VIEW_CHOOSE = "view_choose"
    FILTER_SWITCH = "filter_switch"
    FILTER_RANK = "filter_rank"
    MARK_SWITCH = "mark_switch"
    IMPORTANT_SWITCH = "important_switch"
    FORM_FILL = "form_fill"
    FORM_PRESS = "form_press"
    HANDLE_DRAG = "handle_drag"
    HISTORY_BUTTON = "history_button"
    KEY_PRESS = "key_press"
    NODE_SELECT = "node_select"
    NODE_TO_DESKTOP = "node_to_desktop"
    NODE_TO_TABS = "node_to_tabs"
    OBSERVED = "observed"
    PAGE_MOUSE = "page_mouse"
    PREVIEW_TOGGLE = "preview_toggle"
    PREVIEW_BACK = "preview_back"
    PREVIEW_FORWARD = "preview_forward"
    PANEL_COPY_NAME = "panel_copy_name"
    PANEL_BUTTON = "panel_button"
    PANEL_TAB = "panel_tab"
    PANEL_TAB_CHOOSE = "panel_tab_choose"
    PANEL_TAB_MOVE = "panel_tab_move"
    SELECT = "select"
    TAB_CLOSE = "tab_close"
    TAB_DRAG = "tab_drag"
    TAB_NAME = "tab_name"
    TAB_SELECT = "tab_select"
    TAB_TO_DESKTOP = "tab_to_desktop"
    PREFERENCE_SET = "preference_set"
    WINDOW_CLOSE = "window_close"
    WINDOW_RESIZE = "window_resize"
    WORKSPACE_TAB = "workspace_tab"
    WORKSPACE_TAB_CHOOSE = "workspace_tab_choose"
    WORKSPACE_TAB_MOVE = "workspace_tab_move"


@dataclass(slots=True)
class Step:
    """One action, waiting to be written.

    Attributes:
    * `call` (`Call`): The MCP call that does it.
    * `arguments` (`dict[str, object]`): Its arguments.
    * `key` (`str`): What a later move of the same drag shares, ""
      for a step that never merges.
    * `time` (`float`): Seconds from the start, when it began.
    * `finish` (`Callable[[], dict[str, object]] | None`): Gives the
      arguments known only once Qt has settled (what a gesture's
      thing is bound to, `T.ge~4` #u38k), when it is written.

    Constructor:
    * `Step(call, arguments, key, time, finish)`
    """

    # Constructor arguments:
    call: Call = field()
    arguments: dict[str, object] = field()
    key: str = field()
    time: float = field()
    finish: Callable[[], dict[str, object]] | None = field(default=None)


@dataclass(slots=True)
class Recording:
    """The recording being made.

    Attributes:
    * `path` (`Path`): Its file.
    * `problems` (`Callable[[], list[str]]`): Says where the tabs
      and regions disagree, after each step.

    Attributes (alphabetized):
    * `depth` (`int`): How deep in recorded or quiet calls; only the
      outermost is recorded.
    * `pending` (`Step | None`): The step not yet written.
    * `started` (`float`): When it started (`time.monotonic()`).
    * `timer` (`QTimer | None`): Writes the pending step once Qt has
      been quiet `QUIET_MS`.

    Constructor:
    * `Recording(path, problems)`
    """

    # Constructor arguments:
    path: Path = field()
    problems: Callable[[], list[str]] = field()

    # Remaining attributes (alphabetized):
    depth: int = field(init=False, default=0)
    pending: Step | None = field(init=False, default=None)
    started: float = field(init=False, default=0.0)
    timer: QTimer | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        """Start the clock and the quiet timer."""
        self.started = time.monotonic()
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.setInterval(QUIET_MS)
        self.timer.timeout.connect(self.flush)

    def note(self, taken: Step) -> None:
        """Take a step: merged into the pending one when it is a later
        move of the same drag, else written after it.

        Arguments:
        * `taken` (`Step`): The step.
        """
        pending: Step | None = self.pending
        if pending is not None and taken.key and taken.key == pending.key:
            pending.arguments = taken.arguments
            pending.finish = taken.finish
        else:
            self.flush()
            self.pending = taken
        if self.timer is not None:
            self.timer.start()

    def flush(self) -> None:
        """Write the pending step, with what is wrong now."""
        written: Step | None = self.pending
        if written is None:
            return
        self.pending = None
        if written.finish is not None:
            try:
                written.arguments.update(written.finish())
            except RuntimeError:
                pass  # Its editor is gone: written as it began.
        lines: list[str] = [
            "",
            "[[steps]]",
            f"time = {written.time:.2f}",
            f"call = {toml_value(str(written.call))}",
            "arguments = { "
            + ", ".join(
                f"{name} = {toml_value(value)}"
                for name, value in written.arguments.items()
            )
            + " }",
        ]
        found: list[str] = self.problems()
        if found:
            lines.append(f"problems = {toml_value(found)}")
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write("\n".join(lines) + "\n")


# The recording being made, if any.
RECORDING: list[Recording] = []


# Function `toml_value()`:
def toml_value(value: object) -> str:
    """Return a value as TOML: a string (JSON's escapes are TOML's), an
    integer, or a list of them.

    Arguments:
    * `value` (`object`): The value.

    Returns:
    * (`str`): Its TOML.
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    return json.dumps(str(value))


# Function `begin()`:
def begin(
    layout: str,
    problems: Callable[[], list[str]],
    *,
    shop: Path | None,
    directory: Path = RECORDINGS,
) -> Path:
    """Start recording.

    Arguments:
    * `layout` (`str`): The layout file's text the GUI started from,
      "" for none.
    * `problems` (`Callable[[], list[str]]`): Says where the tabs and
      regions disagree.
    * `shop` (`Path | None`): The shop's `shop.toml`, if one is open.
    * `directory` (`Path`): Where the recording goes.

    Returns:
    * (`Path`): The recording's file.
    """
    path: Path = directory / time.strftime(NAME_FORMAT)
    header: list[str] = [
        "# A recording of the GUI (`T.g~6` #b94); see",
        "# `layeredtree/gui/gui_recorder.py`.",
        f"format = {FORMAT}",
        f"started = {toml_value(time.strftime('%Y-%m-%d %H:%M:%S'))}",
        f"shop = {toml_value('' if shop is None else str(shop))}",
        f"layout = {toml_value(layout)}",
    ]
    path.write_text("\n".join(header) + "\n", encoding="utf-8", newline="\n")
    end()
    RECORDING.append(Recording(path, problems))
    return path


# Function `end()`:
def end() -> None:
    """Stop recording, writing the step still pending."""
    while RECORDING:
        RECORDING.pop().flush()


# Function `recording()`:
def recording() -> Recording | None:
    """Return the recording when a step taken now would be recorded:
    one is being made, and no recorded or quiet call is under way.

    Returns:
    * (`Recording | None`): The recording, or `None`.
    """
    if not RECORDING or RECORDING[0].depth:
        return None
    return RECORDING[0]


# Function `step()`:
@contextmanager
def step(
    call: Call,
    arguments: Callable[[], dict[str, object]],
    *,
    key: str = "",
    finish: Callable[[], dict[str, object]] | None = None,
) -> Iterator[None]:
    """Record an action done inside the `with`, unless it is part of
    another: what it calls inside is not recorded again.

    Arguments:
    * `call` (`Call`): The MCP call that does it.
    * `arguments` (`Callable[[], dict[str, object]]`): Gives its
      arguments, as they are before the action.
    * `key` (`str`): Shared by the moves of one drag, "" for none.
    * `finish` (`Callable[[], dict[str, object]] | None`): Gives the
      arguments known only once Qt has settled, if any.

    Yields:
    * (`None`): While the action runs.
    """
    made: Recording | None = recording()
    if made is not None:
        made.note(
            Step(
                call,
                arguments(),
                key,
                time.monotonic() - made.started,
                finish,
            )
        )
    with quiet():
        yield


# Function `observe()`:
def observe(what: str, details: dict[str, object]) -> None:
    """Record what the program did in answer (`T.d~8` #e82), such as
    a note made, replaced or deleted, even inside a recorded press:
    replayed, it does nothing; it shows what happened then.

    Arguments:
    * `what` (`str`): What was done.
    * `details` (`dict[str, object]`): Its particulars (strings,
      integers, lists of them).
    """
    if not RECORDING:
        return
    made: Recording = RECORDING[0]
    made.note(
        Step(
            Call.OBSERVED,
            {"what": what, "details": json.dumps(details)},
            "",
            time.monotonic() - made.started,
        )
    )


# Function `quiet()`:
@contextmanager
def quiet() -> Iterator[None]:
    """Record nothing inside the `with` (a layout restored, tabs put
    back by [Undo]).

    Yields:
    * (`None`): While it is quiet.
    """
    if not RECORDING:
        yield
        return
    made: Recording = RECORDING[0]
    made.depth += 1
    try:
        yield
    finally:
        made.depth -= 1


# Function `steps()`:
def steps(path: Path) -> list[dict[str, object]]:
    """Read a recording's steps.

    Arguments:
    * `path` (`Path`): The recording.

    Returns:
    * (`list[dict[str, object]]`): Its steps, each with `time`,
      `call`, `arguments` and perhaps `problems`.

    Raises:
    * `ValueError`: When it is of another format, saying so.
    """
    with path.open("rb") as file:
        read: dict[str, object] = tomllib.load(file)
    if read.get("format") != FORMAT:
        raise ValueError(
            f"{path}: recorded with format {read.get('format')!r}; this "
            f"program replays format {FORMAT} (`T.g~6` #k65): record it "
            "again"
        )
    found: object = read.get("steps", [])
    if not isinstance(found, list):
        return []
    return [item for item in found if isinstance(item, dict)]


# Function `put_layout()`:
def put_layout(path: Path, home: Path) -> Path | None:
    """Put a recording's starting layout into a scratch home, so that
    a GUI started there begins where the recording did.

    Arguments:
    * `path` (`Path`): The recording.
    * `home` (`Path`): The scratch home (`start home=...`).

    Returns:
    * (`Path | None`): The layout file written, `None` when the
      recording has no layout or shop.
    """
    # The import waits: `layout` reads the home at import.
    from .layout import layout_path  # pylint: disable=import-outside-toplevel

    with path.open("rb") as file:
        read: dict[str, object] = tomllib.load(file)
    text: object = read.get("layout", "")
    shop: object = read.get("shop", "")
    if not isinstance(text, str) or not text or not isinstance(shop, str):
        return None
    if not shop:
        return None
    where: Path = layout_path(Path(shop), home / "layouts")
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(text, encoding="utf-8", newline="\n")
    return where


# Function `main()`:
def main(arguments: list[str]) -> int:
    """`python3 -m layeredtree.gui.gui_recorder layout FILE HOME`: put a
    recording's layout into a scratch home.

    Arguments:
    * `arguments` (`list[str]`): The command line, after the program.

    Returns:
    * (`int`): 0 when done, 2 for a bad command line.
    """
    if len(arguments) != 3 or arguments[0] != "layout":
        print(
            "usage: python3 -m layeredtree.gui.gui_recorder layout FILE HOME",
            file=sys.stderr,
        )
        return 2
    written: Path | None = put_layout(Path(arguments[1]), Path(arguments[2]))
    print("no layout recorded" if written is None else written)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
