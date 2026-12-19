"""Random runs of tab actions in real windows, checking that the panels
follow the tabs after every step (`T.g~6` #b38)."""

import random
import unittest

from PySide6.QtWidgets import QWidget

from layeredtree.gui import measure, window
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.overrides import override
from layeredtree.tabs import TabWindow
from tests import qt_app

# The runs: how many, and how many steps each (windows are slow).
RUNS: int = 12
STEPS: int = 25

# The nodes the runs use.
NODES: tuple[str, ...] = ("(a)", "(b)", "(c)", "(d)")

# The steps a run takes.
KINDS: tuple[str, ...] = (
    "click",
    "name",
    "eye",
    "close",
    "move",
    "desktop",
    "node_tabs",
    "node_desktop",
    "close_window",
)


# Function `drifted()`:
def drifted(model: App) -> str:
    """Say how the windows' panels have drifted from their tabs, ""
    when they have not.

    Arguments:
    * `model` (`App`): The model every window shows.

    Returns:
    * (`str`): What is wrong, or "".
    """
    # As many windows as the model has, in step.
    if [top.tab_holder for top in window.WINDOWS] != model.tabs.windows:
        return "the windows and the model's windows differ"
    top: window.Window
    for number, top in enumerate(window.WINDOWS):
        holder: TabWindow = top.tab_holder

        # A panel per tab but the tree's, no more.
        nodes: list[str] = [
            tab.node for tab in holder.tabs if not tab.is_tree()
        ]
        if sorted(top.tab_panels) != sorted(nodes):
            return f"window {number}: panels {sorted(top.tab_panels)}"

        # The splitter in the tabs' order: each tab's pane, shown by
        # its eye; a closed tab owns nothing else (#b66, `T.g~6` #g42).
        place: int
        for place, tab in enumerate(holder.tabs):
            widget: QWidget = (
                top.tree_pane if tab.is_tree() else top.tab_panels[tab.node]
            )
            if top.splitter.indexOf(widget) != place:
                return f"window {number}: {tab.node} out of place"
            if widget.isHidden() == tab.eye:
                return f"window {number}: {tab.node} shown against its eye"
        if top.splitter.count() != len(holder.tabs):
            return f"window {number}: {top.splitter.count()} regions"
    return ""


# Function `misplaced()`:
def misplaced() -> str:
    """Say where a window's tabs are not over their regions, measured
    in pixels (#b93), "" when they all are.

    Returns:
    * (`str`): What is wrong, or "".
    """
    number: int
    top: window.Window
    for number, top in enumerate(window.WINDOWS):
        found: list[str] = measure.problems(top)
        if found:
            return f"window {number}: {'; '.join(found)}"
    return ""


class RandomGuiTest(ActingTest):
    """Random tab actions keep the panels in step with the tabs."""

    @override
    def setUp(self) -> None:
        """No shop; windows closed after."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)

    def step(self, chance: random.Random) -> str:
        """Take one random step through a window.

        Arguments:
        * `chance` (`random.Random`): The run's random numbers.

        Returns:
        * (`str`): The step taken, for a failure's message.
        """
        # The step, and what it acts on.
        kind: str = chance.choice(KINDS)
        top: window.Window = chance.choice(window.WINDOWS)
        other: window.Window = chance.choice(window.WINDOWS)
        place: int = chance.randrange(len(top.tab_holder.tabs))
        node: str = chance.choice(NODES)
        where: int = window.WINDOWS.index(top)
        tab: str = top.tab_holder.tabs[place].node
        match kind:
            case "click":
                top.click_node(node)
            case "name":
                self.act("tab_name", node=tab, window_number=where)
            case "eye":
                # Focused by the first click, hidden by the second.
                self.act("tab_name", node=tab, window_number=where)
                self.act("tab_name", node=tab, window_number=where)
            case "close":
                # The workspace tab has no X.
                if place:
                    self.act("tab_close", node=tab, window_number=where)
            case "move":
                self.act(
                    "tab_drag",
                    node=tab,
                    to_window=window.WINDOWS.index(other),
                    at=chance.randrange(len(other.tab_holder.tabs) + 1),
                    window_number=where,
                )
            case "desktop":
                self.act("tab_to_desktop", nodes=[tab], window_number=where)
            case "node_tabs":
                self.act(
                    "node_to_tabs", path=node, at=place, window_number=where
                )
            case "node_desktop":
                self.act("node_to_desktop", path=node, window_number=where)
            case "close_window":
                if len(window.WINDOWS) > 1:
                    self.act("window_close", window_number=where)
            case _:
                raise AssertionError(f"no step {kind!r}")
        qt_app.process_events()
        return f"{kind} w{where} p{place} {node}"

    def test_panels_follow_tabs(self) -> None:
        """After every step, every window's panels match its tabs."""
        seed: int
        for seed in range(RUNS):
            qt_app.close_every_window()
            window.WINDOWS.clear()
            chance: random.Random = random.Random(seed)
            model: App = App(None)
            window.Window(model).show()
            done: list[str] = []
            for _ in range(STEPS):
                done.append(self.step(chance))
                problem: str = drifted(model) or misplaced()
                if problem:
                    self.fail(
                        f"seed {seed}, after {len(done)} steps: {problem}\n"
                        + "\n".join(done[-8:])
                    )


if __name__ == "__main__":
    unittest.main()
