"""Tests for `easycadcam.program.copying`: an item copied between two shops."""

import datetime
import tempfile
import unittest
from pathlib import Path

from layeredtree import copies
from layeredtree.overrides import override

from easycadcam.program import copying, template_id
from easycadcam.program.template_id import DEFINING

# A From shop: a drill kind, one drill, its material.
FROM: dict[str, str] = {
    "shop.toml": 'name = "Library"\n',
    "tools/drill/drill.mechdraw.toml": "# outline\n",
    "tools/drill/drill.kind.toml": "# declaration\n",
    "tools/drill/instances/a_drill/a_drill.toml": (
        'kind = "drill"\nmaterial = "HSS"\n'
    ),
    "tools/drill/instances/a_drill/a_drill.svg": "<svg/>\n",
    "tools/drill/instances/a_drill/docs/notes.md": "# Notes\n",
    "tools/materials/hss/hss.toml": 'name = "HSS"\n',
    "tooling/vise/vise.assembly.toml": "# assembly\n",
    "tooling/vise/jaw.mechdraw.toml": "# jaw\n",
}

# The drill and what it needs.
DRILL: Path = Path("tools/drill/instances/a_drill/a_drill.toml")


class CopyingTest(unittest.TestCase):
    """Copying, refusing, and the origin record."""

    @override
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
            path.write_text(text, encoding="utf-8", newline="\n")
        self.target.mkdir()
        (self.target / "shop.toml").write_text('name = "Garage"\n')

    def template(self, name: str = "drill") -> None:
        """Give the To shop the drill template, under a name, its
        defining files' text the same (`T.d~8` #D18).

        Arguments:
        * `name` (`str`): The template's name there.
        """
        for suffix in (".mechdraw.toml", ".kind.toml"):
            path: Path = self.target / "tools" / name / f"{name}{suffix}"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(
                (self.source / "tools/drill" / f"drill{suffix}").read_bytes()
            )

    def test_copy_with_needs(self) -> None:
        """The drill comes with its whole directory (`T.d~8` #L1) and
        its material, into the template there."""
        self.template()
        copied: list[Path] = copying.copy_item(
            DRILL, self.source, self.target, today=datetime.date(2026, 11, 30)
        )
        self.assertEqual(
            sorted(path.as_posix() for path in copied),
            sorted(
                name
                for name in FROM
                if name.startswith("tools/") and "drill/drill." not in name
            ),
        )

        # Each file's origin is recorded, with its hash and date.
        found: dict[str, copies.Origin] = copies.origins(self.target)
        origin: copies.Origin = found[DRILL.as_posix()]
        self.assertEqual(origin.from_shop, "Library")
        self.assertEqual(origin.date, "2026-11-30")
        self.assertEqual(origin.sha256, copying.digest(self.target / DRILL))

    def test_needs(self) -> None:
        """A drill needs its material, never its template (#D18); an
        assembly its parts."""
        self.assertEqual(
            [need.as_posix() for need in copying.needs(DRILL, self.source)],
            ["tools/materials/hss/hss.toml"],
        )
        vise: Path = Path("tooling/vise/vise.assembly.toml")
        self.assertEqual(
            [need.as_posix() for need in copying.needs(vise, self.source)],
            ["tooling/vise/jaw.mechdraw.toml"],
        )

    def test_refusals(self) -> None:
        """Same shop, already here (same or edited) are refused."""
        self.template()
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
        self.template()
        copying.copy_item(DRILL, self.source, self.target)
        here: Path = self.target / DRILL
        there: Path = self.source / DRILL
        state = copies.CopyState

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
        self.template()
        copying.copy_item(DRILL, self.source, self.target)
        here: Path = self.target / DRILL
        there: Path = self.source / DRILL
        here.write_text('kind = "drill"\nmaterial = "HSS"\n# mine\n')
        there.write_text('kind = "drill"\nmaterial = "HSS"\n# theirs\n')
        state = copies.CopyState
        self.assertEqual(copying.item_state(here, self.target)[0], state.BOTH)
        rows = copies.side_by_side(here.read_text(), there.read_text())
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

    def test_template_brought(self) -> None:
        """No template there: the tool brings its template's defining
        files, then goes into it (`T.d~8` #h40, #h76)."""
        self.assertEqual(
            copying.drop_problem(DRILL, self.source, self.target), ""
        )
        copying.copy_item(DRILL, self.source, self.target)
        self.assertTrue((self.target / DRILL).is_file())
        defining: list[Path] = [
            file
            for file in (self.source / "tools" / "drill").glob("*.toml")
            if file.name.endswith(DEFINING)
        ]
        self.assertTrue(defining)
        for file in defining:
            self.assertTrue(
                (self.target / file.relative_to(self.source)).is_file()
            )

    def test_into_a_renamed_template(self) -> None:
        """A tool goes into the template matching its own, under any
        name, and names it; one edited matches no more (#D18, #d88)."""
        self.template("my_drill")
        copying.copy_item(DRILL, self.source, self.target)
        self.assertTrue(
            (
                self.target / "tools/my_drill/instances/a_drill/a_drill.toml"
            ).is_file()
        )
        self.assertFalse((self.target / DRILL).exists())

        # Its tool names it (#d88).
        self.assertIn(
            'kind = "my_drill"',
            (
                self.target / "tools/my_drill/instances/a_drill/a_drill.toml"
            ).read_text(encoding="utf-8"),
        )

        # Read as TOML: CRLF, comments, spacing, key order and its own
        # `kind =` do not count; a changed value does (#d89).
        outline: Path = self.target / "tools/my_drill/my_drill.mechdraw.toml"
        outline.write_bytes(
            b"# A comment.\r\n" + outline.read_bytes().replace(b"\n", b"\r\n")
        )
        declaration: Path = outline.with_name("my_drill.kind.toml")
        declaration.write_text(
            declaration.read_text(encoding="utf-8").replace(
                'kind = "drill"', 'kind = "my_drill"'
            ),
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(
            template_id.template_hash(outline.parent),
            template_id.template_hash(self.source / "tools/drill"),
        )
        # The same under the outline's old name, or another format
        # (`T.ge~4` #m71, #m78); not with other contents.
        old: Path = outline.with_name("my_drill.outline.toml")
        outline.rename(old)
        lines: list[str] = [
            line
            for line in old.read_text(encoding="utf-8").splitlines()
            if not line.startswith("format")
        ]
        old.write_text(
            "\n".join(['format = "7.0"', *lines]) + "\n", encoding="utf-8"
        )
        self.assertIn('format = "7.0"', old.read_text(encoding="utf-8"))
        self.assertEqual(
            template_id.template_hash(outline.parent),
            template_id.template_hash(self.source / "tools/drill"),
        )
        old.write_text('format = "7.1"\nrevolve = false\n')
        self.assertNotEqual(
            template_id.template_hash(outline.parent),
            template_id.template_hash(self.source / "tools/drill"),
        )

    def test_same_template_not_twice(self) -> None:
        """A drop bringing a template the shop has under another name
        leaves it out; its tools go into the one there (#D18)."""
        self.template("my_drill")
        copying.copy_item(Path("tools/drill"), self.source, self.target)
        self.assertFalse((self.target / "tools/drill").exists())
        self.assertTrue(
            (
                self.target / "tools/my_drill/instances/a_drill/a_drill.toml"
            ).is_file()
        )

    def test_not_copied(self) -> None:
        """An item of the shop's own has no origin."""
        own: Path = self.target / "tools" / "mine.toml"
        own.parent.mkdir(parents=True)
        own.write_text("x = 1\n")
        self.assertEqual(
            copying.item_state(own, self.target),
            (copies.CopyState.NOT_COPIED, None),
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
        (self.target / "tooling/vise/jaw.mechdraw.toml").unlink()
        problem: str = copying.drop_problem(whole, self.source, self.target)
        self.assertIn("1 already here and edited", problem)
        self.assertIn(DRILL.as_posix(), problem)
        with self.assertRaises(ValueError):
            copying.copy_item(whole, self.source, self.target)
        self.assertFalse(
            (self.target / "tooling/vise/jaw.mechdraw.toml").exists()
        )

    def test_never_overwrites_a_need(self) -> None:
        """A need the shop has already is kept as it is."""
        material: Path = self.target / "tools/materials/hss/hss.toml"
        material.parent.mkdir(parents=True)
        material.write_text("mine\n")
        self.template()
        copied: list[Path] = copying.copy_item(DRILL, self.source, self.target)
        self.assertNotIn(Path("tools/materials/hss/hss.toml"), copied)
        self.assertEqual(material.read_text(), "mine\n")


if __name__ == "__main__":
    unittest.main()
