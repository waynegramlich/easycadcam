"""Random runs of the tab model, checking its rules after every step
(`T.g~6` #b37): what hand-written tests miss, such as #b31."""

import random
import unittest

from scraftcam.program.tabs import TREE, Closed, Tabs, TabsError, TabWindow

# The runs: how many, and how many steps each.
RUNS: int = 300
STEPS: int = 60

# The nodes the runs use.
NODES: tuple[str, ...] = ("a", "b", "c", "d", "e", "f")


# Function `broken()`:
def broken(tabs: Tabs) -> str:
    """Say which rule the tabs break, "" when none.

    Arguments:
    * `tabs` (`Tabs`): The tabs.

    Returns:
    * (`str`): The rule broken, or "".
    """
    # Per window: one tree tab, an open eye, a real focus.
    seen: list[str] = []
    holder: TabWindow
    for number, holder in enumerate(tabs.windows):
        trees: int = sum(1 for tab in holder.tabs if tab.is_tree())
        if trees != 1:
            return f"window {number} has {trees} tree tabs"
        if holder.open_count() < 1:
            return f"window {number} shows nothing"
        if not 0 <= holder.focus < len(holder.tabs):
            return f"window {number}'s focus {holder.focus} is off its tabs"
        seen += [tab.node for tab in holder.tabs if not tab.is_tree()]

    # Across windows: a node has one tab at most (#b08).
    twice: set[str] = {node for node in seen if seen.count(node) > 1}
    if twice:
        return f"{sorted(twice)} have two tabs"
    return ""


# Class `Run`:
class Run:
    """One random run: its steps chosen from a seed, its rules checked
    after each.

    Attributes:
    * `chance` (`random.Random`): The run's own random numbers.
    * `tabs` (`Tabs`): The tabs, starting with one window.
    * `closed` (`dict[str, Closed]`): Tabs closed by `node_gone()`,
      to bring back.
    * `done` (`list[str]`): The steps taken, for a failure's message.
    """

    def __init__(self, seed: int) -> None:
        """Start a run.

        Arguments:
        * `seed` (`int`): Its seed: the same seed, the same run.
        """
        self.chance: random.Random = random.Random(seed)
        self.tabs: Tabs = Tabs()
        self.tabs.new_window()
        self.closed: dict[str, Closed] = {}
        self.done: list[str] = []

    def window(self) -> int:
        """Return a window's place at random.

        Returns:
        * (`int`): The place.
        """
        return self.chance.randrange(len(self.tabs.windows))

    def place(self, window: int) -> int:
        """Return a tab's place in a window at random.

        Arguments:
        * `window` (`int`): The window's place.

        Returns:
        * (`int`): The tab's place.
        """
        return self.chance.randrange(len(self.tabs.windows[window].tabs))

    def step(self) -> None:
        """Take one step at random; a refusal the rules call for is
        fine, any other error is not."""
        # The step, and what it acts on.
        kind: str = self.chance.choice(
            (
                "click",
                "click_tab",
                "eye",
                "close",
                "move",
                "desktop",
                "new_window",
                "close_window",
                "open_at",
                "node_desktop",
                "gone",
                "back",
            )
        )
        window: int = self.window()
        place: int = self.place(window)
        node: str = self.chance.choice(NODES)
        other: int = self.window()
        self.done.append(f"{kind} w{window} p{place} {node} w{other}")

        # The step itself; refusals allowed only where the rules say.
        try:
            self.act(kind, window, place, node, other)
        except TabsError as error:
            message: str = str(error)
            allowed: tuple[str, ...] = (
                "always shows",
                "tree tab",
                "already has a tab",
            )
            if not any(reason in message for reason in allowed):
                raise

    def act(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self, kind: str, window: int, place: int, node: str, other: int
    ) -> None:
        """Do one kind of step: on a tab, or on windows and nodes.

        Arguments:
        * `kind` (`str`): The step's kind.
        * `window` (`int`): A window's place.
        * `place` (`int`): A tab's place in it.
        * `node` (`str`): A node.
        * `other` (`int`): Another window's place (perhaps the same).
        """
        tabs: Tabs = self.tabs
        match kind:
            case "click":
                tabs.click(window, node)
            case "click_tab":
                tabs.click_tab(window, place)
            case "eye":
                tabs.toggle_eye(window, place)
            case "close":
                tabs.close(window, place)
            case "move":
                at: int = self.chance.randrange(
                    len(tabs.windows[other].tabs) + 1
                )
                tabs.move(window, place, to=other, at=at)
            case "desktop":
                tabs.to_desktop(window, place)
            case _:
                self.act_on_windows(kind, window, place, node)

    def act_on_windows(
        self, kind: str, window: int, place: int, node: str
    ) -> None:
        """Do one step on windows or nodes.

        Arguments:
        * `kind` (`str`): The step's kind.
        * `window` (`int`): A window's place.
        * `place` (`int`): A place on its tab bar.
        * `node` (`str`): A node.
        """
        tabs: Tabs = self.tabs
        match kind:
            case "new_window":
                # A hidden tree is only for the desktop drops, which add
                # an open tab at once.
                tabs.new_window()
            case "close_window":
                if len(tabs.windows) > 1:
                    tabs.close_window(window)
            case "open_at":
                tabs.open_at(window, node, at=place)
            case "node_desktop":
                tabs.node_to_desktop(node)
            case "gone":
                closed: Closed | None = tabs.node_gone(node)
                if closed is not None:
                    self.closed[node] = closed
            case "back":
                if node in self.closed and tabs.find(node) is None:
                    tabs.node_back(self.closed.pop(node), fallback=window)
            case _:
                raise AssertionError(f"no step {kind!r}")


class RandomTabsTest(unittest.TestCase):
    """Random runs keep the tab rules."""

    def test_rules_hold(self) -> None:
        """Every rule holds after every step of every run."""
        seed: int
        for seed in range(RUNS):
            run: Run = Run(seed)
            for _ in range(STEPS):
                run.step()
                problem: str = broken(run.tabs)
                if problem:
                    self.fail(
                        f"seed {seed}, after {len(run.done)} steps: "
                        f"{problem}\n" + "\n".join(run.done[-8:])
                    )

    def test_tree_nodes_never_doubled(self) -> None:
        """No step makes a tab for the tree's own name."""
        run: Run = Run(0)
        with self.assertRaises(TabsError):
            run.tabs.click(0, TREE)


if __name__ == "__main__":
    unittest.main()
