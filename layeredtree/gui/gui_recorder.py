"""Record what a person does with the GUI's windows, tabs and handles,
as the MCP calls that do the same, so that it can be replayed
(`T.g~6` #b94).

Every run of the GUI shown on screen records into
`/tmp/easycadcam_YYYY-MM-DD_HH:MM.rec` (the user's choice: a bug is
seldom planned); a second run in the same minute adds `_2`.  The file
is TOML (format 4, `T.mi~2` #S4): the
layout the GUI started from; `[start]`, all it showed as the first
action began (`gui_states.py`); one `[[steps]]` table per action,
written once Qt has settled, with:

* `time`, `call` and `arguments`: the MCP call;
* `changes`: each field it changed, its `area`, `field`, `from` and
  `to`; or `no_change = true`;
* `focus`: the area the input focus went to, when it moved to another,
  with all that the area `left` and the one `entered` then showed;
* `problems`: the places where the tabs and their regions then
  disagree (`measure.problems()`);

and `[end]`, all it showed when the recording ended.  What changed
between two actions (a search that finished, a file read again) is a
step of its own, `observed`, which a replay does not make.

To replay one: start the GUI with the recorded layout (`python3 -m
APPLICATION recording layout FILE HOME` puts it in a scratch home),
then call `replay file=FILE` over MCP.  It checks each step's
changes, and stops at the first difference (`replays.py`).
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

from ..exposed.exposed import ExposedError
from ..gui_states import Change, State, change_tables, changes
from ..packages import require
from ..replays import BETWEEN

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
# editor's tree path (`T.ge~4` #u38g-k, #u43b); 4 since each step says
# what it changed (`T.mi~2` #S4).
FORMAT: int = 4

# How long Qt must be quiet before a step is written (a handle's or
# a window edge's drag is one step, however many moves it takes).
QUIET_MS: int = 300


class Call(StrEnum):
    """The MCP calls a recording holds (`window_exposed.py`, and the
    drawing editors' in `editor_exposed.py`, `T.ge~4` #u34)."""

    BRANCH_OPEN = "branch_open"
    DOC_PAGE = "doc_page"
    EDITOR_BUTTON = "button"
    EDITOR_GESTURE = "gesture"
    EDITOR_LABEL = "label"
    EDITOR_MOUSE = "editor_mouse"
    EDITOR_TAB = "editor_tab"
    EDITOR_TAB_CHOOSE = "editor_tab_choose"
    EDITOR_TAB_MOVE = "editor_tab_move"
    EDITOR_TABS_LET_GO = "editor_tabs_let_go"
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
    PANEL_TABS_LET_GO = "panel_tabs_let_go"
    SCROLL = "scroll"
    SELECT = "select"
    SELECTION_CLEAR = "selection_clear"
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
    WORKSPACE_TABS_LET_GO = "workspace_tabs_let_go"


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
    * `observed` (`list[Step]`): What the program did in answer, each
      an `observed` step written after this one.

    Constructor:
    * `Step(call, arguments, key, time, finish)`
    """

    # Constructor arguments:
    call: Call = field()
    arguments: dict[str, object] = field()
    key: str = field()
    time: float = field()
    finish: Callable[[], dict[str, object]] | None = field(default=None)

    # Remaining attributes (alphabetized):
    observed: list[Step] = field(init=False, default_factory=list)


# Function `_no_state()`:
def _no_state() -> State:
    """Return no state: a recording made without a GUI (a test's).

    Returns:
    * (`State`): Empty.
    """
    return {}


# Function `_no_focus()`:
def _no_focus() -> str:
    """Return no area with the input focus.

    Returns:
    * (`str`): "".
    """
    return ""


@dataclass(slots=True)
class Recording:  # pylint: disable=too-many-instance-attributes
    """The recording being made.

    Attributes:
    * `path` (`Path`): Its file.
    * `problems` (`Callable[[], list[str]]`): Says where the tabs
      and regions disagree, after each step.
    * `look` (`Callable[[], State]`): Returns all the GUI shows
      (`state.gather()`).
    * `focused` (`Callable[[], str]`): Returns the area with the input
      focus, "" for none (`state.focused_area()`).

    Attributes (alphabetized):
    * `area` (`str`): The area last seen with the input focus.
    * `depth` (`int`): How deep in recorded or quiet calls; only the
      outermost is recorded.
    * `last` (`State | None`): What the GUI showed when last looked
      at; `None` before the first action.
    * `pending` (`Step | None`): The step not yet written.
    * `started` (`float`): When it started (`time.monotonic()`).
    * `timer` (`QTimer | None`): Writes the pending step once Qt has
      been quiet `QUIET_MS`.

    Constructor:
    * `Recording(path, problems, look, focused)`
    """

    # Constructor arguments:
    path: Path = field()
    problems: Callable[[], list[str]] = field()
    look: Callable[[], State] = field(default=_no_state)
    focused: Callable[[], str] = field(default=_no_focus)

    # Remaining attributes (alphabetized):
    area: str = field(init=False, default="")
    depth: int = field(init=False, default=0)
    last: State | None = field(init=False, default=None)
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

    def now(self) -> float:
        """Return the seconds since the start."""
        return time.monotonic() - self.started

    def note(self, taken: Step, *, done: bool = False) -> None:
        """Take a step: merged into the pending one when it is a later
        move of the same drag, else written after it.

        Arguments:
        * `taken` (`Step`): The step.
        * `done` (`bool`): True when its action was already made (a
          branch Qt opened): what changed since is its doing.
        """
        pending: Step | None = self.pending
        if pending is not None and taken.key and taken.key == pending.key:
            pending.arguments = taken.arguments
            pending.finish = taken.finish
        else:
            self.settle()
            if not done or self.last is None:
                self.catch_up()
            self.pending = taken
        self.wait()

    def settle(self) -> None:
        """Write the pending step, if any, with what it changed so far:
        the person is about to do something else."""
        if self.pending is not None:
            self.flush()

    def observe(self, seen: Step) -> None:
        """Take what the program did in answer to the pending step,
        written after it; or alone, when nothing is pending.

        Arguments:
        * `seen` (`Step`): The `observed` step.
        """
        if self.pending is None:
            self.pending = seen
        else:
            self.pending.observed.append(seen)
        self.wait()

    def wait(self) -> None:
        """Write what is pending once Qt has been quiet a while."""
        if self.timer is not None:
            self.timer.start()

    def seen(self) -> State | None:
        """Look at the GUI.

        Returns:
        * (`State | None`): All it shows; `None` while part of it is
          being deleted (looked at again at the next step).
        """
        try:
            return self.look()
        except (ExposedError, RuntimeError):
            return None

    def moved(self) -> tuple[str, str]:
        """Return the areas the input focus left and entered since it
        was last looked at; both "" when it did not move (or no widget
        of the GUI has it now).

        Returns:
        * (`tuple[str, str]`): The two areas.
        """
        area: str = self.focused()
        if not area or area == self.area:
            return "", ""
        left: str = self.area
        self.area = area
        return left, area

    def changed(self) -> list[str]:
        """Look at the GUI, and return what changed since the last look
        as a step's lines of TOML.

        Returns:
        * (`list[str]`): `changes`, and `focus`, `left` and `entered`
          when the input focus moved; empty when nothing changed.
        """
        now: State | None = self.seen()
        if now is None or self.last is None:
            return []
        lines: list[str] = []
        found: list[Change] = changes(self.last, now)
        self.last = now
        if found:
            lines.append(f"changes = {toml_value(change_tables(found))}")
        left: str
        entered: str
        left, entered = self.moved()
        if entered:
            lines.append(f"focus = {toml_value(entered)}")
            if left in now:
                lines.append(f"left = {toml_value(now[left])}")
            if entered in now:
                lines.append(f"entered = {toml_value(now[entered])}")
        return lines

    def catch_up(self) -> None:
        """Before an action: write `[start]` when it is the first, else
        what changed since the last one, as a step of its own."""
        if self.last is not None:
            lines: list[str] = self.changed()
            if lines:
                self.write(
                    [
                        *step_lines(
                            Step(
                                Call.OBSERVED,
                                {"what": BETWEEN, "details": "{}"},
                                "",
                                self.now(),
                            )
                        ),
                        *lines,
                    ]
                )
            return
        self.last = self.seen()
        self.area = self.focused()
        if self.last is not None:
            self.write(state_tables("start", self.last))

    def flush(self) -> None:
        """Write the pending step with what it changed and what is
        wrong now; with none, what changed on its own."""
        written: Step | None = self.pending
        if written is None:
            if self.last is not None:
                self.catch_up()
            return
        self.pending = None
        if written.finish is not None:
            try:
                written.arguments.update(written.finish())
            except RuntimeError:
                pass  # Its editor is gone: written as it began.
        lines: list[str] = self.changed()
        if not any(line.startswith("changes = ") for line in lines):
            lines.insert(0, "no_change = true")
        found: list[str] = self.problems()
        if found:
            lines.append(f"problems = {toml_value(found)}")
        self.write([*step_lines(written), *lines])
        each: Step
        for each in written.observed:
            self.write(step_lines(each))

    def finish(self) -> None:
        """End the recording: the pending step, then `[end]`."""
        if self.timer is not None:
            self.timer.stop()
        self.flush()
        if self.last is None:
            self.catch_up()  # Nothing was done: `[start]` says so.
        if self.last is not None:
            self.write(state_tables("end", self.last))

    def write(self, lines: list[str]) -> None:
        """Add lines to the file.

        Arguments:
        * `lines` (`list[str]`): The lines.
        """
        if lines:
            with self.path.open("a", encoding="utf-8", newline="\n") as file:
                file.write("\n".join(lines) + "\n")


# Function `step_lines()`:
def step_lines(written: Step) -> list[str]:
    """Return a step's first lines of TOML: its time, call and
    arguments.

    Arguments:
    * `written` (`Step`): The step.

    Returns:
    * (`list[str]`): The lines, after a blank one.
    """
    return [
        "",
        "[[steps]]",
        f"time = {written.time:.2f}",
        f"call = {toml_value(str(written.call))}",
        f"arguments = {toml_value(written.arguments)}",
    ]


# Function `state_tables()`:
def state_tables(name: str, shown: State) -> list[str]:
    """Return a whole state as tables of TOML, one per area.

    Arguments:
    * `name` (`str`): `start` or `end`.
    * `shown` (`State`): The state.

    Returns:
    * (`list[str]`): The lines.
    """
    lines: list[str] = []
    area: str
    for area in shown:
        lines += ["", f"[{name}.{json.dumps(area)}]"]
        lines += [
            f"{toml_key(key)} = {toml_value(value)}"
            for key, value in shown[area].items()
        ]
    return lines


# The recording being made, if any.
RECORDING: list[Recording] = []


# Function `toml_key()`:
def toml_key(key: str) -> str:
    """Return a TOML key: bare when it may be, else quoted.

    Arguments:
    * `key` (`str`): The key.

    Returns:
    * (`str`): Its TOML.
    """
    bare: bool = key.isascii() and key.replace("_", "a").isalnum()
    return key if bare else json.dumps(key, ensure_ascii=False)


# Function `toml_value()`:
def toml_value(value: object) -> str:
    """Return a value as TOML: a string (JSON's escapes are TOML's), a
    number, a list or a table of them.

    Arguments:
    * `value` (`object`): The value.

    Returns:
    * (`str`): Its TOML, on one line.
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        inside: str = ", ".join(
            f"{toml_key(str(key))} = {toml_value(item)}"
            for key, item in value.items()
        )
        return f"{{ {inside} }}" if inside else "{}"
    # TOML wants DEL escaped too, which JSON leaves as it is.
    return json.dumps(str(value)).replace("\x7f", "\\u007f")


# Function `begin()`:
# All but the first two by keyword (R0913).
def begin(  # pylint: disable=too-many-arguments
    layout: str,
    problems: Callable[[], list[str]],
    *,
    shop: Path | None,
    directory: Path = RECORDINGS,
    look: Callable[[], State] = _no_state,
    focused: Callable[[], str] = _no_focus,
    roots: dict[str, str] | None = None,
) -> Path:
    """Start recording.

    Arguments:
    * `layout` (`str`): The layout file's text the GUI started from,
      "" for none.
    * `problems` (`Callable[[], list[str]]`): Says where the tabs and
      regions disagree.
    * `shop` (`Path | None`): The shop's `shop.toml`, if one is open.
    * `directory` (`Path`): Where the recording goes.
    * `look` (`Callable[[], State]`): Returns all the GUI shows.
    * `focused` (`Callable[[], str]`): Returns the area with the input
      focus.
    * `roots` (`dict[str, str] | None`): Each source's directory, by
      its name, so that a replay finds its files where they are there.

    Returns:
    * (`Path`): The recording's file.
    """
    path: Path = free_path(directory / time.strftime(NAME_FORMAT))
    header: list[str] = [
        "# A recording of the GUI (`T.g~6` #b94); see",
        "# `layeredtree/gui/gui_recorder.py`.",
        f"format = {FORMAT}",
        f"started = {toml_value(time.strftime('%Y-%m-%d %H:%M:%S'))}",
        f"shop = {toml_value('' if shop is None else str(shop))}",
        f"layout = {toml_value(layout)}",
        f"roots = {toml_value({} if roots is None else roots)}",
    ]
    path.write_text("\n".join(header) + "\n", encoding="utf-8", newline="\n")
    end()
    RECORDING.append(Recording(path, problems, look, focused))
    return path


# Function `free_path()`:
def free_path(path: Path) -> Path:
    """Return a recording's path that no file has yet, so that a run
    started in the same minute as another keeps both (`T.mi~2` #y26).

    Arguments:
    * `path` (`Path`): The path wanted, `NAME.rec`.

    Returns:
    * (`Path`): It, else `NAME_2.rec`, `NAME_3.rec`, ....
    """
    free: Path = path
    number: int = 1
    while free.exists():
        number += 1
        free = path.with_name(f"{path.stem}_{number}{path.suffix}")
    return free


# Function `end()`:
def end() -> None:
    """Stop recording, writing the step still pending and `[end]`."""
    while RECORDING:
        RECORDING.pop().finish()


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
    done: bool = False,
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
    * `done` (`bool`): True when the action was already made.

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
                made.now(),
                finish,
            ),
            done=done,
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
    made.observe(
        Step(
            Call.OBSERVED,
            {"what": what, "details": json.dumps(details)},
            "",
            made.now(),
        )
    )


# Function `focus_moved()`:
def focus_moved() -> None:
    """Note, once Qt has settled, that the input focus may be in
    another area (`T.mi~2` #y10); part of the pending step, if any."""
    made: Recording | None = recording()
    if made is not None and made.last is not None:
        made.wait()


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
      `call`, `arguments`, and `changes` or `no_change`, perhaps
      `focus`, `left`, `entered` and `problems`.

    Raises:
    * `ValueError`: When it is of another format, saying so.
    """
    found: object = load(path).get("steps", [])
    if not isinstance(found, list):
        return []
    return [item for item in found if isinstance(item, dict)]


# Function `load()`:
def load(path: Path) -> dict[str, object]:
    """Read a whole recording.

    Arguments:
    * `path` (`Path`): The recording.

    Returns:
    * (`dict[str, object]`): Its tables (the module's docstring).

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
    return read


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
    """`python3 -m APPLICATION recording layout FILE HOME`: put a
    recording's layout into a scratch home.

    Arguments:
    * `arguments` (`list[str]`): The command line, after the program.

    Returns:
    * (`int`): 0 when done, 2 for a bad command line.
    """
    if len(arguments) != 3 or arguments[0] != "layout":
        print(
            "usage: python3 -m APPLICATION recording layout FILE HOME",
            file=sys.stderr,
        )
        return 2
    written: Path | None = put_layout(Path(arguments[1]), Path(arguments[2]))
    print("no layout recorded" if written is None else written)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
