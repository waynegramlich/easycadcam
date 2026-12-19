"""Recordings (`layeredtree.exposed.steps`) written, read back and
played on the sample calls (`T.t~5` #q21): before, only
`easycadcam`'s outline recordings reached them."""

import dataclasses
import unittest

from layeredtree.exposed import samples, steps
from layeredtree.exposed.exposed import ExposedError
from layeredtree.exposed.steps import Player, Recording, Step

# `samples` is imported for what it exposes (`add`, `corners`).
del samples

# A recording of the sample calls: a section, a step to read, views,
# times and states.
SAMPLE: Recording = Recording(
    "Adding",
    "Two sums and some corners.",
    "",
    (
        Step(
            "add",
            {"a": 2, "b": 3},
            narration="Two and three.",
            state="5",
            section="## Sums\n\nThe first part.",
            time=1.5,
            view=(2.0, 10.0, -4.5),
        ),
        Step("", {}, narration="Nothing to do here."),
        Step("add", {"a": 0.5, "b": -1}, state="-0.5"),
        Step("corners", {"count": 2}, narration="Two corners."),
    ),
    "1.2.3",
    (640, 480),
)


class MarkdownTest(unittest.TestCase):
    """A recording as its `.steps.md` text."""

    def test_round_trip(self) -> None:
        """Written, then read back, it is the same recording."""
        text: str = steps.recording_markdown(SAMPLE)
        self.assertIn("* Two and three.", text)
        self.assertIn("## Sums", text)
        self.assertIn("viewport = [640, 480]", text)
        self.assertEqual(steps.recording_from_markdown(text, "x"), SAMPLE)

    def test_bad_trailers(self) -> None:
        """No trailer, another format, bad TOML or a bad viewport are
        refused, naming the file."""
        text: str = steps.recording_markdown(SAMPLE)
        cut: str = text[: text.index("<!-- recording")]
        broken: str
        for broken in (
            cut,
            text.replace(f"format = {steps.FORMAT}", "format = 99"),
            text.replace("viewport = [640, 480]", "viewport = [640]"),
            text.replace("viewport = [640, 480]", "viewport = = 1"),
        ):
            with self.subTest(broken=broken[-80:]):
                with self.assertRaises(ExposedError) as caught:
                    steps.recording_from_markdown(broken, "a.steps.md")
                self.assertIn("a.steps.md", str(caught.exception))

    def test_comment_closed_early(self) -> None:
        """A state holding `-->` would end its comment: refused."""
        bad: Recording = dataclasses.replace(
            SAMPLE,
            steps=(dataclasses.replace(SAMPLE.steps[0], state="a --> b"),),
        )
        with self.assertRaises(ExposedError):
            steps.recording_markdown(bad)

    def test_calls(self) -> None:
        """A call's values: numbers, words, quoted text, `->`; too
        many refused; each written back as read."""
        self.assertEqual(
            steps.parse_call("add 2, 3.5"), ("add", {"a": 2, "b": 3.5})
        )
        self.assertEqual(
            steps.parse_call('add true, "x, y"'),
            ("add", {"a": True, "b": "x, y"}),
        )
        self.assertEqual(
            steps.parse_call("add Undo -> Grid"),
            ("add", {"a": "Undo", "b": "Grid"}),
        )
        with self.assertRaises(ExposedError):
            steps.parse_call("add 1, 2, 3")
        step: Step = Step("add", {"a": 2.0, "b": '"quoted"'})
        self.assertEqual(
            steps.parse_call(steps.call_text(step)),
            ("add", {"a": 2, "b": '"quoted"'}),
        )


class PlayerTest(unittest.TestCase):
    """A recording played, each step's state checked."""

    def player(self, recording: Recording) -> Player:
        """Return a player of the sample calls, which change nothing.

        Arguments:
        * `recording` (`Recording`): What it plays.

        Returns:
        * (`Player`): The player.
        """

        # Function `depth()`:
        def depth() -> int:
            """Return the undo depth: nothing is ever changed."""
            return 0

        # Function `undo()`:
        def undo() -> None:
            """Undo nothing."""

        return Player(recording, {}, depth, undo)

    def test_all_match(self) -> None:
        """Every state matches; the read only step runs nothing."""
        player: Player = self.player(SAMPLE)
        self.assertEqual(player.narration(0), "Two and three.")
        self.assertEqual(player.mismatches(), [])
        self.assertEqual(player.done, 4)
        with self.assertRaises(ExposedError):
            player.forward()

    def test_mismatch_and_failure(self) -> None:
        """A state that differs is reported by its lines, and a failing
        step by its error; either ends the run (`T.mi~2` #y13)."""
        fails: Step = Step("add", {"a": 1})
        wrong: Recording = dataclasses.replace(
            SAMPLE,
            steps=(
                dataclasses.replace(SAMPLE.steps[0], state="6"),
                fails,
                SAMPLE.steps[2],
            ),
        )
        found: list[str] = self.player(wrong).mismatches()
        self.assertEqual(len(found), 1)
        self.assertIn("step 1: add 2, 3", found[0])
        self.assertIn("-6", found[0])
        self.assertIn("+5", found[0])
        wrong = dataclasses.replace(
            SAMPLE, steps=(SAMPLE.steps[0], fails, SAMPLE.steps[2])
        )
        found = self.player(wrong).mismatches()
        self.assertEqual(len(found), 1)
        self.assertIn("step 2: add 1", found[0])
        self.assertIn("failed:", found[0])

    def test_backward(self) -> None:
        """Back over a step run; with none run, refused."""
        player: Player = self.player(SAMPLE)
        with self.assertRaises(ExposedError):
            player.backward()
        self.assertEqual(player.forward(), "5")
        player.backward()
        self.assertEqual(player.done, 0)


if __name__ == "__main__":
    unittest.main()
