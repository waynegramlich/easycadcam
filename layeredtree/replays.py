"""Check a replay against its recording, step by step (`T.mi~2` #S6,
#y13).

A recording says what each step changed (`gui/gui_recorder.py`); a
replay makes the step again and compares what it changed now.  The
first difference ends the replay, shown with its area: what comes
after it follows from it.  The recording's directories, anywhere in
its calls and states, stand for those the same sources have here.

This module knows nothing of Qt: `window_exposed.replay()` makes the
calls and looks at the GUI; the tutorials' player
(`exposed/steps.py`) shares `differing()`.
"""

import difflib
import re
from dataclasses import dataclass, field

from .gui_states import Area, Change, State, change_tables, changes

# The fields that hang on the size of the window: compared only when
# every window starts as large as it was recorded.
SIZED: frozenset[str] = frozenset({"height", "scroll", "width", "widths"})

# The call of a step the program made, not the person; and what its
# `what` is when it holds what changed between two actions.
OBSERVED: str = "observed"
BETWEEN: str = "between"


# Function `differing()`:
def differing(recorded: list[str], now: list[str]) -> list[str]:
    """Return the lines that differ between a recording and a replay.

    Arguments:
    * `recorded` (`list[str]`): The recording's lines.
    * `now` (`list[str]`): The replay's.

    Returns:
    * (`list[str]`): Each line only recorded, after `-`, and each only
      in the replay, after `+`; empty when all match.
    """
    return [
        line
        for line in difflib.unified_diff(recorded, now, n=0, lineterm="")
        if not line.startswith(("---", "+++", "@@"))
    ]


# Function `moved()`:
def moved(value: object, roots: dict[str, str]) -> object:
    """Return a recorded value with its directories put where they are
    here.

    Arguments:
    * `value` (`object`): A JSON value.
    * `roots` (`dict[str, str]`): Each recorded directory's place here.

    Returns:
    * (`object`): The value, its strings (a table's keys too) changed.
    """
    if isinstance(value, str) and roots:
        # The longest first, for one inside another; only whole names.
        either: str = "|".join(
            re.escape(each) for each in sorted(roots, key=len, reverse=True)
        )
        return re.sub(
            rf"({either})(?![\w.-])",
            lambda found: roots[found.group(1)],
            value,
        )
    if isinstance(value, list):
        return [moved(item, roots) for item in value]
    if isinstance(value, dict):
        return {
            moved(key, roots): moved(item, roots)
            for key, item in value.items()
        }
    return value


# Function `table_changes()`:
def table_changes(tables: object) -> list[Change]:
    """Return a step's recorded `changes` as changes.

    Arguments:
    * `tables` (`object`): The tables, as TOML gave them.

    Returns:
    * (`list[Change]`): The changes; what is no table is left out.
    """
    if not isinstance(tables, list):
        return []
    return [
        Change(
            str(table.get("area", "")),
            str(table.get("field", "")),
            table.get("from"),
            table.get("to"),
        )
        for table in tables
        if isinstance(table, dict)
    ]


# Function `merged()`:
def merged(found: list[Change]) -> list[Change]:
    """Return one change per field for changes made one after another:
    the net effect, a field put back left out.

    Arguments:
    * `found` (`list[Change]`): The changes, in order.

    Returns:
    * (`list[Change]`): The net ones, in the order first changed.
    """
    net: dict[tuple[str, str], Change] = {}
    each: Change
    for each in found:
        key: tuple[str, str] = (each.area, each.name)
        first: Change | None = net.get(key)
        if first is None:
            net[key] = each
            continue
        before: object = first.before
        after: object = each.after

        # A list's change names only the items gone and new.
        if (
            isinstance(before, list)
            and isinstance(first.after, list)
            and isinstance(each.before, list)
            and isinstance(after, list)
        ):
            gone: list[object] = [
                *(item for item in before if item not in after),
                *(item for item in each.before if item not in first.after),
            ]
            after = [
                *(item for item in first.after if item not in each.before),
                *(item for item in after if item not in before),
            ]
            before = gone
        net[key] = Change(each.area, each.name, before, after)
    return [each for each in net.values() if each.before != each.after]


# Class `Checker`:
@dataclass(slots=True)
class Checker:
    """Compares a replay with its recording.

    Attributes:
    * `recording` (`dict[str, object]`): The recording, as
      `gui_recorder.load()` reads it.
    * `here` (`dict[str, str]`): Each source's directory here, by name.
    * `start` (`State`): All the GUI shows before the first step.
    * `checked` (`bool`): Whether the recording says what it showed;
      else nothing can be compared.
    * `roots` (`dict[str, str]`): Each recorded directory's place here.
    * `sized` (`bool`): Whether the windows start as large as they were
      recorded, so that widths and scrolling are compared.
    * `steps` (`list[dict[str, object]]`): The recording's steps.

    Constructor:
    * `Checker(recording, here, start)`
    """

    # Constructor arguments:
    recording: dict[str, object] = field(init=True)
    here: dict[str, str] = field(init=True)
    start: State = field(init=True)

    # Remaining attributes (alphabetized):
    checked: bool = field(init=False, default=False)
    roots: dict[str, str] = field(init=False, default_factory=dict)
    sized: bool = field(init=False, default=False)
    steps: list[dict[str, object]] = field(init=False, default_factory=list)

    # Method `Checker.__post_init__()`:
    def __post_init__(self) -> None:
        """Find where the recorded directories are here, and whether
        the windows are as large."""
        roots: object = self.recording.get("roots", {})
        if isinstance(roots, dict):
            self.roots = {
                str(place): self.here[name]
                for name, place in roots.items()
                if name in self.here
            }
        steps: object = self.recording.get("steps", [])
        if isinstance(steps, list):
            self.steps = [item for item in steps if isinstance(item, dict)]
        began: State = self.began()
        self.checked = bool(began)
        self.sized = all(
            began.get(area, {}).get(name) == fields.get(name)
            for area, fields in self.start.items()
            for name in ("width", "height")
        )

    # Method `Checker.began()`:
    def began(self) -> State:
        """Return what the recording showed at its start.

        Returns:
        * (`State`): The state, its directories put here; empty when
          the recording does not say.
        """
        start: object = moved(self.recording.get("start", {}), self.roots)
        if not isinstance(start, dict):
            return {}
        return {
            str(area): dict(fields)
            for area, fields in start.items()
            if isinstance(fields, dict)
        }

    # Method `Checker.arguments()`:
    def arguments(self, index: int) -> dict[str, object]:
        """Return a step's arguments, its directories put here.

        Arguments:
        * `index` (`int`): The step, from 0.

        Returns:
        * (`dict[str, object]`): The arguments by name.
        """
        found: object = moved(
            self.steps[index].get("arguments", {}), self.roots
        )
        if not isinstance(found, dict):
            return {}
        return {str(name): value for name, value in found.items()}

    # Method `Checker.expected()`:
    def expected(self, index: int) -> list[Change]:
        """Return what a step changed when recorded, with what changed
        on its own before the next: a replay can not tell them apart.

        Arguments:
        * `index` (`int`): The step, from 0.

        Returns:
        * (`list[Change]`): The changes, directories put here.
        """
        found: list[Change] = []
        step: dict[str, object]
        for step in [
            self.steps[index],
            *self.answers(index),
        ]:
            found += table_changes(moved(step.get("changes", []), self.roots))
        return merged(found)

    # Method `Checker.answers()`:
    def answers(self, index: int) -> list[dict[str, object]]:
        """Return the `observed` steps right after a step.

        Arguments:
        * `index` (`int`): The step, from 0.

        Returns:
        * (`list[dict[str, object]]`): The steps.
        """
        found: list[dict[str, object]] = []
        step: dict[str, object]
        for step in self.steps[index + 1 :]:
            if step.get("call") != OBSERVED:
                break
            found.append(step)
        return found

    # Method `Checker.compared()`:
    def compared(self, found: list[Change]) -> dict[str, list[str]]:
        """Return the changes a replay compares, as lines by area.

        Arguments:
        * `found` (`list[Change]`): The changes.

        Returns:
        * (`dict[str, list[str]]`): Each area's lines, sorted.
        """
        lines: dict[str, list[str]] = {}
        each: Change
        for each in found:
            if not self.sized and each.name in SIZED:
                continue
            text: str = f"{each.name}: {each.before!r} -> {each.after!r}"
            if not each.name:
                # A whole area come or gone, with what it shows.
                shown: object = (
                    each.before if each.after is None else each.after
                )
                text = "gone" if each.after is None else "new"
                if isinstance(shown, dict):
                    text = f"{text}: {self.fields(shown)!r}"
            lines.setdefault(each.area, []).append(text)
        return {area: sorted(texts) for area, texts in lines.items()}

    # Method `Checker.fields()`:
    def fields(self, shown: Area) -> Area:
        """Return an area's fields that are compared.

        Arguments:
        * `shown` (`Area`): The area.

        Returns:
        * (`Area`): It, less what hangs on the window's size.
        """
        return {
            name: value
            for name, value in shown.items()
            if self.sized or name not in SIZED
        }

    # Method `Checker.start_differs()`:
    def start_differs(self) -> list[str]:
        """Compare where the replay starts with where the recording
        did.

        Returns:
        * (`list[str]`): The lines that differ, under their areas;
          empty when they agree, or nothing can be compared.
        """
        if not self.checked:
            return []
        found: list[Change] = changes(self.began(), self.start)
        return self.by_area({}, self.compared(found))

    # Method `Checker.differs()`:
    def differs(self, index: int, before: State, after: State) -> list[str]:
        """Compare what a step changed now with what it did.

        Arguments:
        * `index` (`int`): The step, from 0.
        * `before` (`State`): What the GUI showed before it.
        * `after` (`State`): What it shows now.

        Returns:
        * (`list[str]`): The lines that differ, under their areas;
          empty when they agree, or nothing can be compared.
        """
        if not self.checked:
            return []
        now: list[Change] = table_changes(
            change_tables(changes(before, after))
        )
        return self.by_area(
            self.compared(self.expected(index)), self.compared(now)
        )

    # Method `Checker.by_area()`:
    def by_area(
        self, recorded: dict[str, list[str]], now: dict[str, list[str]]
    ) -> list[str]:
        """Return the lines that differ, each area's under its name.

        Arguments:
        * `recorded` (`dict[str, list[str]]`): The recording's lines, by
          area.
        * `now` (`dict[str, list[str]]`): The replay's.

        Returns:
        * (`list[str]`): The lines.
        """
        lines: list[str] = []
        area: str
        for area in dict.fromkeys([*recorded, *now]):
            found: list[str] = differing(
                recorded.get(area, []), now.get(area, [])
            )
            if found:
                lines += [f"  {area}", *(f"    {line}" for line in found)]
        return lines
