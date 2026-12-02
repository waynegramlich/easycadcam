"""Random runs of tab actions in real windows, checking that the panels
follow the tabs after every step (`T.g~6` #b38)."""

import random
import unittest

from PySide6.QtWidgets import QWidget

from scraftcam.gui import measure, window
from scraftcam.gui.app import App
from scraftcam.tabs import TabWindow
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

        # The splitter in the tabs' order: each tab's region, its pane
        # or, its eye closed, its strip (#b66, #b68); each pane shown
        # by its eye; a strip only for each closed tab.
        place: int
        for place, tab in enumerate(holder.tabs):
            widget: QWidget = (
                top.tree_pane if tab.is_tree() else top.tab_panels[tab.node]
            )
            region: QWidget | None = (
                widget if tab.eye else top.strips.get(tab.node)
            )
            if region is None or top.splitter.indexOf(region) != place:
                return f"window {number}: {tab.node} out of place"
            if widget.isHidden() == tab.eye:
                return f"window {number}: {tab.node} shown against its eye"
        closed: list[str] = [tab.node for tab in holder.tabs if not tab.eye]
        if sorted(top.strips) != sorted(closed):
            return f"window {number}: strips {sorted(top.strips)}"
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


class RandomGuiTest(unittest.TestCase):
    """Random tab actions keep the panels in step with the tabs."""

    def setUp(self) -> None:
        """No shop; windows closed after."""
        qt_app.shop_alone(self)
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
        match kind:
            case "click":
                top.click_node(node)
            case "name":
                top.tab_name(place)
            case "eye":
                top.tab_eye(place)
            case "close":
                top.tab_close(place)
            case "move":
                top.move_tab(
                    place,
                    other,
                    chance.randrange(len(other.tab_holder.tabs) + 1),
                )
            case "desktop":
                top.tab_to_desktop(place)
            case "node_tabs":
                top.node_to_tabs(node, place)
            case "node_desktop":
                top.node_to_desktop(node)
            case "close_window":
                if len(window.WINDOWS) > 1:
                    top.close()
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
            model: App = App(None, None)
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
