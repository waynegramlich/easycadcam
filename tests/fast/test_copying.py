"""Tests for `scraftcam.copying`: an item copied between two shops."""

import datetime
import tempfile
import unittest
from pathlib import Path

from scraftcam import copying

# A From shop: a drill kind, one drill, its material.
FROM: dict[str, str] = {
    "shop.toml": 'name = "Library"\n',
    "tools/drill/drill.outline.toml": "# outline\n",
    "tools/drill/drill.kind.toml": "# declaration\n",
    "tools/drill/instances/a_drill/a_drill.toml": (
        'kind = "drill"\nmaterial = "HSS"\n'
    ),
    "tools/drill/instances/a_drill/a_drill.svg": "<svg/>\n",
    "tools/drill/instances/a_drill/docs/notes.md": "# Notes\n",
    "tools/materials/hss/hss.toml": 'name = "HSS"\n',
    "tooling/vise/vise.assembly.toml": "# assembly\n",
    "tooling/vise/jaw.outline.toml": "# jaw\n",
}

# The drill and what it needs.
DRILL: Path = Path("tools/drill/instances/a_drill/a_drill.toml")


class CopyingTest(unittest.TestCase):
    """Copying, refusing, and the origin record."""

    def setUp(self) -> None:
        """Write the From shop and an empty To shop."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.source: Path = Path(scratch) / "from"
        self.target: Path = Path(scratch) / "to"
        for name, text in FROM.items():
            path: Path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.target.mkdir()
        (self.target / "shop.toml").write_text('name = "Garage"\n')

    def test_copy_with_needs(self) -> None:
        """The drill comes with its whole directory (`T.d~8` #L1), its
        kind and its material."""
        copied: list[Path] = copying.copy_item(
            DRILL, self.source, self.target, today=datetime.date(2026, 11, 30)
        )
        self.assertEqual(
            sorted(path.as_posix() for path in copied),
            sorted(name for name in FROM if name.startswith("tools/")),
        )

        # Each file's origin is recorded, with its hash and date.
        found: dict[str, copying.Origin] = copying.origins(self.target)
        origin: copying.Origin = found[DRILL.as_posix()]
        self.assertEqual(origin.from_shop, "Library")
        self.assertEqual(origin.date, "2026-11-30")
        self.assertEqual(origin.sha256, copying.digest(self.target / DRILL))

    def test_needs(self) -> None:
        """A drill needs its kind and material; an assembly its parts."""
        self.assertEqual(
            [str(need) for need in copying.needs(DRILL, self.source)],
            [
                "tools/drill/drill.kind.toml",
                "tools/drill/drill.outline.toml",
                "tools/materials/hss/hss.toml",
            ],
        )
        vise: Path = Path("tooling/vise/vise.assembly.toml")
        self.assertEqual(
            [str(need) for need in copying.needs(vise, self.source)],
            ["tooling/vise/jaw.outline.toml"],
        )

    def test_refusals(self) -> None:
        """Same shop, already here (same or edited) are refused."""
        self.assertIn(
            "already in this shop",
            copying.drop_problem(DRILL, self.source, self.source),
        )
        copying.copy_item(DRILL, self.source, self.target)
        self.assertEqual(
            copying.drop_problem(DRILL, self.source, self.target),
            "Already here, the same.",
        )
        (self.target / DRILL).write_text("kind = 'drill'\n")
        self.assertIn(
            "edited", copying.drop_problem(DRILL, self.source, self.target)
        )
        with self.assertRaises(ValueError):
            copying.copy_item(DRILL, self.source, self.target)

    def test_states_and_update(self) -> None:
        """Same; update available (taken by [Update]); edited here;
        both changed; origin lost (#983)."""
        copying.copy_item(DRILL, self.source, self.target)
        here: Path = self.target / DRILL
        there: Path = self.source / DRILL
        state = copying.CopyState

        # Same, then changed there: [Update] takes it.
        self.assertEqual(copying.item_state(here, self.target)[0], state.SAME)
        there.write_text('kind = "drill"\nmaterial = "HSS"\n# v2\n')
        self.assertEqual(
            copying.item_state(here, self.target)[0], state.UPDATE
        )
        self.assertEqual(copying.update_item(here, self.target), [here])
        self.assertEqual(here.read_text(), there.read_text())
        self.assertEqual(copying.item_state(here, self.target)[0], state.SAME)

        # Edited here; then there too; then gone there.
        here.write_text("mine\n")
        self.assertEqual(
            copying.item_state(here, self.target)[0], state.EDITED
        )
        there.write_text("theirs\n")
        self.assertEqual(copying.item_state(here, self.target)[0], state.BOTH)
        self.assertEqual(copying.update_item(here, self.target), [])
        there.unlink()
        self.assertEqual(copying.item_state(here, self.target)[0], state.LOST)

    def test_both_changed(self) -> None:
        """Side by side, then [Keep Mine] (edited here) or [Take
        Theirs] (the same as there) (#a33)."""
        copying.copy_item(DRILL, self.source, self.target)
        here: Path = self.target / DRILL
        there: Path = self.source / DRILL
        here.write_text('kind = "drill"\nmaterial = "HSS"\n# mine\n')
        there.write_text('kind = "drill"\nmaterial = "HSS"\n# theirs\n')
        state = copying.CopyState
        self.assertEqual(copying.item_state(here, self.target)[0], state.BOTH)
        rows = copying.side_by_side(here.read_text(), there.read_text())
        self.assertEqual(rows[-1], ("# mine", "# theirs", True))
        self.assertFalse(rows[0][2])

        copying.keep_mine(here, self.target)
        self.assertEqual(
            copying.item_state(here, self.target)[0], state.EDITED
        )
        there.write_text("theirs again\n")
        self.assertEqual(copying.item_state(here, self.target)[0], state.BOTH)
        copying.take_theirs(here, self.target)
        self.assertEqual(here.read_text(), "theirs again\n")
        self.assertEqual(copying.item_state(here, self.target)[0], state.SAME)

    def test_not_copied(self) -> None:
        """An item of the shop's own has no origin."""
        own: Path = self.target / "tools" / "mine.toml"
        own.parent.mkdir(parents=True)
        own.write_text("x = 1\n")
        self.assertEqual(
            copying.item_state(own, self.target),
            (copying.CopyState.NOT_COPIED, None),
        )

    def test_directory_and_shop(self) -> None:
        """A directory brings every item under it; a whole shop all its
        tools and tooling; identical ones are skipped, and one edited
        here refuses the whole drop (#a65, #a66)."""
        drills: Path = Path("tools/drill")
        self.assertEqual(
            copying.drop_problem(drills, self.source, self.target), ""
        )
        copying.copy_item(drills, self.source, self.target)
        self.assertTrue((self.target / DRILL).is_file())

        # The whole shop: the vise too; the drills, the same, skipped.
        whole: Path = Path(".")
        self.assertEqual(
            copying.drop_problem(whole, self.source, self.target), ""
        )
        copying.copy_item(whole, self.source, self.target)
        self.assertTrue(
            (self.target / "tooling/vise/vise.assembly.toml").is_file()
        )
        self.assertEqual(
            copying.drop_problem(whole, self.source, self.target),
            "Already here, the same.",
        )

        # Edited here: nothing copied, the first named.
        (self.target / DRILL).write_text("mine\n")
        (self.target / "tooling/vise/jaw.outline.toml").unlink()
        problem: str = copying.drop_problem(whole, self.source, self.target)
        self.assertIn("1 already here and edited", problem)
        self.assertIn(DRILL.as_posix(), problem)
        with self.assertRaises(ValueError):
            copying.copy_item(whole, self.source, self.target)
        self.assertFalse(
            (self.target / "tooling/vise/jaw.outline.toml").exists()
        )

    def test_never_overwrites_a_need(self) -> None:
        """A need the shop has already is kept as it is."""
        material: Path = self.target / "tools/materials/hss/hss.toml"
        material.parent.mkdir(parents=True)
        material.write_text("mine\n")
        copied: list[Path] = copying.copy_item(DRILL, self.source, self.target)
        self.assertNotIn(Path("tools/materials/hss/hss.toml"), copied)
        self.assertEqual(material.read_text(), "mine\n")


if __name__ == "__main__":
    unittest.main()
