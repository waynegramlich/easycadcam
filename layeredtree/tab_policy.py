"""How a row of tabs behaves, without any widgets (`T.ge~4` #q62).

A `TabStrip` holds a row's state: the tabs' names left to right, which
are open, which has the focus, and which are chosen by their circles
to be dragged together.  A `TabPolicy` holds the rules: what a click
on a tab's name does (or why it is refused), how chosen tabs move,
and how a kept order is put back.  Each way tabs behave is a policy
of its own, a subclass, tweaked over time; the widget asks its policy
and draws the strip.

* `OneOpen` (the drawing editors' tabs, #q58, #q59): exactly one tab
  is open, and it has the focus; a tab is a mode.  A click on a
  closed tab opens it and closes the one open; a click on the open
  one does nothing, quietly, its tooltip saying why (`T.ge~4` #u33):
  it is no mistake, and its green says it is open.

The window's own rules stay in `tabs.py` for now (#q74).  This
module knows nothing of Qt.
"""

from dataclasses import dataclass, field

from .overrides import override

# The tooltip of the open tab of a `OneOpen` row, whose click does
# nothing (#q58, `T.ge~4` #u33).
ALWAYS_ONE: str = "Open: click another tab to change modes"


class TabPolicyError(Exception):
    """A tab action its policy refuses; the message says why."""


# Class `TabStrip`:
@dataclass(slots=True)
class TabStrip:
    """A row of tabs, left to right.

    Attributes:
    * `names` (`list[str]`): Each tab's name, unique, left to right.
    * `opened` (`list[bool]`): Whether each tab is open.
    * `focus` (`int`): The focused tab's place; -1 for none.
    * `chosen` (`list[bool]`): Whether each tab's circle is chosen,
      to be dragged with the others chosen.
    * `barred` (`list[str]`): Why each tab can not be opened now (a
      locked drawing's changing modes), "" when it can; a barred tab
      is greyed, saying why (`R.ldr`: prevent, don't refuse after).

    Constructor:
    * `TabStrip(names)`
    """

    # Constructor arguments:
    names: list[str] = field(init=True)

    # Remaining attributes (alphabetized):
    barred: list[str] = field(init=False, default_factory=list)
    chosen: list[bool] = field(init=False, default_factory=list)
    focus: int = field(init=False, default=-1)
    opened: list[bool] = field(init=False, default_factory=list)

    def __post_init__(self) -> None:
        """Check the names: at least one, none twice; every tab
        starts closed and not chosen.

        Raises:
        * `ValueError`: when there are no names, or one repeats.
        """
        if not self.names:
            raise ValueError("A row of tabs needs at least one tab.")
        if len(set(self.names)) != len(self.names):
            raise ValueError(f"A tab name repeats: {self.names}.")
        self.opened = [False] * len(self.names)
        self.chosen = [False] * len(self.names)
        self.barred = [""] * len(self.names)

    # Method `TabStrip.place()`:
    def place(self, name: str) -> int:
        """Return a tab's place.

        Arguments:
        * `name` (`str`): Its name.

        Returns:
        * (`int`): Its place, from 0.

        Raises:
        * `TabPolicyError`: when no tab has that name.
        """
        if name not in self.names:
            raise TabPolicyError(f"No tab named {name!r}.")
        return self.names.index(name)

    # Method `TabStrip.focused()`:
    def focused(self) -> str:
        """Return the focused tab's name, "" for none.

        Returns:
        * (`str`): Its name.
        """
        return self.names[self.focus] if self.focus >= 0 else ""

    # Method `TabStrip.reorder()`:
    def reorder(self, names: list[str]) -> None:
        """Put the tabs in a new order, each keeping its state.

        Arguments:
        * `names` (`list[str]`): Every name, once, in the new order.
        """
        focused: str = self.focused()
        old: list[str] = list(self.names)
        self.opened = [self.opened[old.index(name)] for name in names]
        self.chosen = [self.chosen[old.index(name)] for name in names]
        self.barred = [self.barred[old.index(name)] for name in names]
        self.names = list(names)
        self.focus = self.names.index(focused) if focused else -1


# Class `TabPolicy`:
class TabPolicy:
    """The rules every row of tabs shares; a subclass gives its own
    clicks.

    Attributes:
    * `kind` (`str`): The policy's name, for messages and MCP (a
      class attribute).
    """

    kind: str = "tabs"

    # Method `TabPolicy.start()`:
    def start(self, strip: TabStrip) -> None:
        """Give a new row its first state: here the first tab open and
        focused.

        Arguments:
        * `strip` (`TabStrip`): The row.
        """
        strip.opened = [place == 0 for place in range(len(strip.names))]
        strip.focus = 0

    # Method `TabPolicy.click_problem()`:
    def click_problem(self, strip: TabStrip, place: int) -> str:
        """Say why a click on a tab's name is refused, "" when it is
        not.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Returns:
        * (`str`): The reason, for the tab's tooltip and the message
          line: here only why it is barred.
        """
        return strip.barred[place]

    # Method `TabPolicy.tip()`:
    def tip(self, strip: TabStrip, place: int) -> str:
        """Return a tab's tooltip, "" for the usual one: here why a
        click is refused.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Returns:
        * (`str`): The tooltip, or "".
        """
        return self.click_problem(strip, place)

    # Method `TabPolicy.set_barred()`:
    def set_barred(self, strip: TabStrip, place: int, why: str) -> None:
        """Bar a tab, saying why, or with "" let it be opened again.
        An open tab barred closes, the first one not barred opening
        in its place (none: it stays open).

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.
        * `why` (`str`): Why it is barred; "" for not.
        """
        strip.barred[place] = why
        if not why or not strip.opened[place]:
            return
        other: int
        for other in range(len(strip.names)):
            if not strip.barred[other]:
                strip.opened[place] = False
                self.click_quietly(strip, other)
                return

    # Method `TabPolicy.click()`:
    def click(self, strip: TabStrip, place: int) -> None:
        """Click a tab's name: here it opens and takes the focus.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Raises:
        * `TabPolicyError`: when `click_problem()` gives a reason.
        """
        problem: str = self.click_problem(strip, place)
        if problem:
            raise TabPolicyError(problem)
        strip.opened[place] = True
        strip.focus = place

    # Method `TabPolicy.choose()`:
    def choose(self, strip: TabStrip, place: int) -> bool:
        """Click a tab's circle: it is chosen, or let go (a click
        toggles where several are moved together, `R.ldr` Circles).

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Returns:
        * (`bool`): Whether it is now chosen.
        """
        strip.chosen[place] = not strip.chosen[place]
        return strip.chosen[place]

    # Method `TabPolicy.dragged()`:
    def dragged(self, strip: TabStrip, place: int) -> list[str]:
        """Return the tabs a drag from a tab takes: every chosen one
        when it is chosen, else it alone.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab dragged.

        Returns:
        * (`list[str]`): Their names, left to right.
        """
        if not strip.chosen[place]:
            return [strip.names[place]]
        return [
            name
            for name, chosen in zip(strip.names, strip.chosen, strict=True)
            if chosen
        ]

    # Method `TabPolicy.move()`:
    def move(self, strip: TabStrip, names: list[str], *, at: int) -> None:
        """Drop tabs together at a place, in their order, each keeping
        its state (as the window's `Tabs.move_many()`).

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `names` (`list[str]`): The tabs moved.
        * `at` (`int`): Where they land, counted before they leave
          (0 to the number of tabs).
        """
        moving: list[str] = [name for name in strip.names if name in names]
        before: int = sum(
            1
            for place, name in enumerate(strip.names)
            if name in moving and place < at
        )
        rest: list[str] = [name for name in strip.names if name not in moving]
        landing: int = min(max(at - before, 0), len(rest))
        strip.reorder(rest[:landing] + moving + rest[landing:])

    # Method `TabPolicy.kept()`:
    def kept(self, strip: TabStrip) -> tuple[list[str], str]:
        """Return what is kept of a row between runs (#q63): its order
        and its focused tab.

        Arguments:
        * `strip` (`TabStrip`): The row.

        Returns:
        * (`tuple[list[str], str]`): The names in order, and the
          focused one ("" for none).
        """
        return list(strip.names), strip.focused()

    # Method `TabPolicy.restore()`:
    def restore(self, strip: TabStrip, order: list[str], focus: str) -> None:
        """Put a kept order and focus back on a started row: the names
        kept come first in their order, any new ones after in their
        shipped order; names no longer shipped are ignored, and so is
        a focus on one.

        Arguments:
        * `strip` (`TabStrip`): The row, started.
        * `order` (`list[str]`): The kept order.
        * `focus` (`str`): The kept focused tab.
        """
        known: list[str] = [name for name in order if name in strip.names]
        known = list(dict.fromkeys(known))
        strip.reorder(
            known + [name for name in strip.names if name not in known]
        )
        if focus in strip.names:
            self.click_quietly(strip, strip.names.index(focus))

    # Method `TabPolicy.click_quietly()`:
    def click_quietly(self, strip: TabStrip, place: int) -> None:
        """Click a tab's name, doing nothing when it is refused.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.
        """
        if not self.click_problem(strip, place):
            self.click(strip, place)


# Class `OneOpen`:
class OneOpen(TabPolicy):
    """Exactly one tab open, focused: the drawing editors' modes
    (#q58, #q59)."""

    kind: str = "one open"

    # Method `OneOpen.click_problem()`:
    @override
    def click_problem(self, strip: TabStrip, place: int) -> str:
        """Refuse a click on a barred tab; a click on the open one is
        no mistake, and does nothing (`T.ge~4` #u33).

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Returns:
        * (`str`): Why it is barred; else "".
        """
        return strip.barred[place]

    # Method `OneOpen.tip()`:
    @override
    def tip(self, strip: TabStrip, place: int) -> str:
        """Return a tab's tooltip: why it is barred, or `ALWAYS_ONE` on
        the open one (`T.ge~4` #u33).

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Returns:
        * (`str`): The tooltip; "" for the usual one.
        """
        if strip.barred[place]:
            return strip.barred[place]
        return ALWAYS_ONE if strip.opened[place] else ""

    # Method `OneOpen.click()`:
    @override
    def click(self, strip: TabStrip, place: int) -> None:
        """Open a closed tab and focus it, closing the one open.

        Arguments:
        * `strip` (`TabStrip`): The row.
        * `place` (`int`): The tab's place.

        Raises:
        * `TabPolicyError`: on a barred tab (why).
        """
        problem: str = self.click_problem(strip, place)
        if problem:
            raise TabPolicyError(problem)
        strip.opened = [at == place for at in range(len(strip.names))]
        strip.focus = place
