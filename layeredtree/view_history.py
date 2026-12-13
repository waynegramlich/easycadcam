"""What a window's Preview has shown, for ◀ Back and Forward ▶
(`T.ge~4` #o29-#o38).  No Qt here.

Back and Forward change only what is looked at, never a file: they
are not [Undo] and [Redo] (#o33).  Each step keeps the node shown,
the tree's open branches and the page's scroll spot, so a step back
finds the view as it was (#o36).  Like a browser's, the history is
the window's own, not saved, at most `LIMIT` steps; a new step after
going back drops the steps forward of it (#o38).
"""

from dataclasses import dataclass, field

# The most steps kept; the oldest go first (#o38).
LIMIT: int = 100


@dataclass(frozen=True, slots=True)
class ViewStep:
    """One view: what the Preview showed, and how.

    Attributes:
    * `node` (`str`): The node shown.
    * `opened` (`tuple[str, ...]`): The tree's open branches.
    * `scroll` (`int`): The page's scroll spot.

    Constructor:
    * `ViewStep(node, opened, scroll)`
    """

    # Constructor arguments:
    node: str = field()
    opened: tuple[str, ...] = field(default=())
    scroll: int = field(default=0)


@dataclass(slots=True)
class ViewHistory:
    """The steps a window's Preview went through.

    Attributes:
    * `place` (`int`): The step shown now; -1 before the first.
    * `steps` (`list[ViewStep]`): The steps, oldest first.

    Constructor:
    * `ViewHistory()`
    """

    # Remaining attributes (alphabetized):
    place: int = field(init=False, default=-1)
    steps: list[ViewStep] = field(init=False, default_factory=list)

    def went(self, step: ViewStep, now: ViewStep | None = None) -> None:
        """Add a new step, shown now: the steps forward of the place
        are dropped, and the oldest beyond `LIMIT`.

        Arguments:
        * `step` (`ViewStep`): The new step.
        * `now` (`ViewStep | None`): The view being left, as it is
          now (its scroll spot, its branches); `None` to keep it as
          it was.
        """
        if now is not None and self.place >= 0:
            self.steps[self.place] = now
        if self.place >= 0 and self.steps[self.place].node == step.node:
            self.steps[self.place] = step
            del self.steps[self.place + 1 :]
            return
        del self.steps[self.place + 1 :]
        self.steps.append(step)
        del self.steps[: max(0, len(self.steps) - LIMIT)]
        self.place = len(self.steps) - 1

    def can_go(self, way: int) -> bool:
        """Tell whether there is a step that way.

        Arguments:
        * `way` (`int`): -1 for Back, 1 for Forward.

        Returns:
        * (`bool`): Whether there is one.
        """
        return 0 <= self.place + way < len(self.steps)

    def go(self, way: int, now: ViewStep | None = None) -> ViewStep | None:
        """Step Back or Forward.

        Arguments:
        * `way` (`int`): -1 for Back, 1 for Forward.
        * `now` (`ViewStep | None`): The view being left, as it is
          now; `None` to keep it as it was.

        Returns:
        * (`ViewStep | None`): The step to show; `None` when there is
          none that way.
        """
        if not self.can_go(way):
            return None
        if now is not None:
            self.steps[self.place] = now
        self.place += way
        return self.steps[self.place]

    def drop(self, way: int) -> ViewStep | None:
        """Drop the step just gone to (its node is gone), and go on
        the same way to the next one.

        Arguments:
        * `way` (`int`): -1 for Back, 1 for Forward.

        Returns:
        * (`ViewStep | None`): The next step that way; `None` when
          there is none (the place is then the last step left that
          way, if any).
        """
        del self.steps[self.place]
        if way < 0:
            self.place -= 1
        if 0 <= self.place < len(self.steps):
            return self.steps[self.place]
        self.place = min(max(self.place, 0), len(self.steps) - 1)
        return None
