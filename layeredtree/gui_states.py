"""What the GUI shows, as plain data, and what changed between two
looks at it (`T.mi~2` #S2, #y02).

A state is one table of fields per area of the GUI.  The areas, by
name:

* `gui`: the message line, the selection, [Undo] and [Redo];
* `window 0`: a window: its size, its tabs and its top line;
* `window 0 > workspace`: its Workspace tab: the sub-tabs, the tree's
  open branches, the view and its switches, the search;
* `window 0 > preview`: its Preview tab;
* `window 0 > tab NODE`: one tab's panel;
* `window 0 > form`: the newest form floating in it;
* `editor NAME`: a drawing editor.

A recording keeps the whole state where it starts and ends, and after
each step only what changed (`changes()`); a replay compares the two.
This module knows nothing of Qt: `gui/state.py` gathers the states.
"""

from dataclasses import dataclass, field

# One area's fields, each a JSON value; and every area's, by name.
type Area = dict[str, object]
type State = dict[str, Area]

# What separates an area's parts.
PART: str = " > "

# The area every state has.
GUI: str = "gui"


class StateError(Exception):
    """No such area; the message names those there are."""


# Function `window_area()`:
def window_area(number: int, part: str = "") -> str:
    """Return the name of a window's area, or of a part of it.

    Arguments:
    * `number` (`int`): The window, from 0.
    * `part` (`str`): `workspace`, `preview`, `tab NODE`, `form`, or
      "" for the window itself.

    Returns:
    * (`str`): The area's name.
    """
    name: str = f"window {number}"
    return f"{name}{PART}{part}" if part else name


# Function `pick()`:
def pick(state: State, area: str) -> State:
    """Return an area of a state, with the parts inside it.

    Arguments:
    * `state` (`State`): The whole state.
    * `area` (`str`): The area's name; "" for everything.

    Returns:
    * (`State`): The areas picked, by name.

    Raises:
    * `StateError`: When there is no such area.
    """
    if not area:
        return dict(state)
    found: State = {
        name: fields
        for name, fields in state.items()
        if name == area or name.startswith(f"{area}{PART}")
    }
    if not found:
        raise StateError(f"no area `{area}`; there are: {', '.join(state)}")
    return found


# Class `Change`:
@dataclass(frozen=True, slots=True)
class Change:
    """One field that differs between two states.

    Attributes:
    * `area` (`str`): The area's name.
    * `name` (`str`): The field's name; "" when the whole area came or
      went.
    * `before` (`object`): Its value before, `None` when it was not
      there; of a list, only the items gone, unless only their order
      changed.
    * `after` (`object`): Its value after, likewise.

    Constructor:
    * `Change(area, name, before, after)`
    """

    # Constructor arguments:
    area: str = field(init=True)
    name: str = field(init=True)
    before: object = field(init=True)
    after: object = field(init=True)

    # Method `Change.text()`:
    def text(self) -> str:
        """Return the change as a line for a person.

        Returns:
        * (`str`): `AREA: FIELD: BEFORE -> AFTER`.
        """
        if not self.name:
            return f"{self.area}: {'gone' if self.after is None else 'new'}"
        return f"{self.area}: {self.name}: {self.before!r} -> {self.after!r}"


# Function `_listed()`:
def _listed(
    before: list[object], after: list[object]
) -> tuple[object, object]:
    """Return how two lists differ: the items gone and the items new,
    or both whole when only their order or their repeats changed.

    Arguments:
    * `before` (`list[object]`): The list before.
    * `after` (`list[object]`): The list after.

    Returns:
    * (`tuple[object, object]`): What to keep of each.
    """
    gone: list[object] = [item for item in before if item not in after]
    new: list[object] = [item for item in after if item not in before]
    return (gone, new) if gone or new else (before, after)


# Function `changes()`:
def changes(before: State, after: State) -> list[Change]:
    """Return what differs between two states, area by area, in the
    order of the state before, what is new last.

    Arguments:
    * `before` (`State`): The state before.
    * `after` (`State`): The state after.

    Returns:
    * (`list[Change]`): The changes; empty when nothing changed.
    """
    found: list[Change] = []
    area: str
    for area in [*before, *(name for name in after if name not in before)]:
        # An area come or gone is one change, its fields with it.
        if area not in after or area not in before:
            found.append(Change(area, "", before.get(area), after.get(area)))
            continue
        old: Area = before[area]
        new: Area = after[area]
        name: str
        for name in [*old, *(each for each in new if each not in old)]:
            was: object = old.get(name)
            now: object = new.get(name)
            if was == now:
                continue
            if isinstance(was, list) and isinstance(now, list):
                was, now = _listed(was, now)
            found.append(Change(area, name, was, now))
    return found


# Function `change_tables()`:
def change_tables(found: list[Change]) -> list[dict[str, object]]:
    """Return changes as plain tables, for MCP and recordings.

    Arguments:
    * `found` (`list[Change]`): The changes.

    Returns:
    * (`list[dict[str, object]]`): Each one's `area`, `field`, `from`
      and `to`; what was not there is left out, as TOML has no null.
    """
    tables: list[dict[str, object]] = []
    each: Change
    for each in found:
        table: dict[str, object] = {"area": each.area}
        if each.name:
            table["field"] = each.name
        if each.before is not None:
            table["from"] = each.before
        if each.after is not None:
            table["to"] = each.after
        tables.append(table)
    return tables


# Function `state_lines()`:
def state_lines(state: State) -> list[str]:
    """Return a state as lines for a person: each area, then its
    fields that hold something, indented.

    Arguments:
    * `state` (`State`): The state.

    Returns:
    * (`list[str]`): The lines.
    """
    lines: list[str] = []
    area: str
    fields: Area
    for area, fields in state.items():
        lines.append(area)
        name: str
        value: object
        for name, value in fields.items():
            if value in ("", [], {}):
                continue
            if isinstance(value, list) and len(str(value)) > 60:
                lines.append(f"  {name}:")
                lines.extend(f"    {item}" for item in value)
            else:
                lines.append(f"  {name}: {value}")
    return lines
