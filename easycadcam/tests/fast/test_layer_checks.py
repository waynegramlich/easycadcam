"""Tests of the consistency checks (`T.d~8` #S1): the generic ones in
`overlay/checks.py` and the shop hooks in `shop_checks.py`."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree import docs_html
from layeredtree.application import tree_flavor
from layeredtree.check_layers import main
from layeredtree.drawing.diagram_file import Diagram, diagram_text
from layeredtree.drawing.diagram_svg import diagram_svg
from layeredtree.drawing.looks import Label
from layeredtree.layers import Flavor, Layer, Mode, package_layers
from layeredtree.notes import Note, notes_text
from layeredtree.overlay.checks import Issue, Severity, check_layers
from layeredtree.overrides import override

from easycadcam.program import places
from easycadcam.program.shop_checks import CHECKS


class ChecksTest(unittest.TestCase):
    """Each check on a small scratch tree, and the package clean."""

    @override
    def setUp(self) -> None:
        """Make a scratch directory."""
        self.top: Path = Path(tempfile.mkdtemp())

    @override
    def tearDown(self) -> None:
        """Remove the scratch directory."""
        shutil.rmtree(self.top)

    def found(self, layers: list[Layer]) -> list[tuple[str, str, str]]:
        """Return the issues as (path, severity, first word of text)."""
        issues: list[Issue] = check_layers(layers, CHECKS)
        return [
            (str(issue.path), str(issue.severity), issue.text.split(":")[0])
            for issue in issues
        ]

    def plain(self, name: str = "plain") -> Layer:
        """Return an empty shop-kind layer with no `shop.toml`."""
        root: Path = self.top / name
        root.mkdir()
        (root / "README.md").write_text("# Plain\n", encoding="utf-8")
        return Layer(name, root, tree_flavor(), Mode.READ_WRITE)

    def test_names(self) -> None:
        """Bad names, case clashes, backups and long paths."""
        layer: Layer = self.plain()
        (layer.root / "AUX.md").write_text("x", encoding="utf-8")
        (layer.root / "page.md~").write_text("x", encoding="utf-8")
        (layer.root / "#page.md#").write_text("x", encoding="utf-8")
        deep: Path = layer.root / ("d" * 120)
        deep.mkdir()
        (deep / "README.md").write_text("# D\n", encoding="utf-8")
        (deep / ("f" * 90)).write_text("x", encoding="utf-8")
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn(("AUX.md", "Important", "Bad name"), found)
        self.assertIn(("page.md~", "Other", "An editor's backup file."), found)
        self.assertIn(
            ("#page.md#", "Other", "An editor's backup file."), found
        )
        self.assertIn(
            (
                f"{'d' * 120}/{'f' * 90}",
                "Other",
                "The path is longer than 200 characters.",
            ),
            found,
        )

    def test_case_clash(self) -> None:
        """Two names differing only in case are one name."""
        layer: Layer = self.plain()
        (layer.root / "Page.md").write_text("a", encoding="utf-8")
        (layer.root / "page.md").write_text("b", encoding="utf-8")
        found: list[tuple[str, str, str]] = self.found([layer])
        clashes: list[tuple[str, str, str]] = [
            item for item in found if item[2] == "Duplicate name"
        ]
        self.assertEqual(len(clashes), 1)
        self.assertEqual(clashes[0][1], "Important")

    def test_missing_readme(self) -> None:
        """A node directory with no page; `docs/` and `_diagrams/` need
        none (`T.ge~4` #m60)."""
        layer: Layer = self.plain()
        (layer.root / "tools").mkdir()
        (layer.root / "docs").mkdir()
        (layer.root / "_diagrams").mkdir()
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn(("tools", "Internal", "No page"), found)
        self.assertNotIn(("docs", "Internal", "No page"), found)
        self.assertNotIn(("_diagrams", "Internal", "No page"), found)

    def test_unreadable_toml(self) -> None:
        """A `.toml` that is not TOML, or of another N."""
        layer: Layer = self.plain()
        (layer.root / "bad.toml").write_text("= x", encoding="utf-8")
        (layer.root / "new.toml").write_text(
            'format = "9.0"\n', encoding="utf-8"
        )
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn(("bad.toml", "Important", "Unreadable"), found)
        self.assertIn(("new.toml", "Important", "Unreadable"), found)

    def shop(self) -> Layer:
        """Return a scratch copy of the example shop, as a layer."""
        root: Path = self.top / "shop"
        shutil.copytree(places.EXAMPLE_SHOP, root)
        return Layer("shop", root, tree_flavor(), Mode.READ_WRITE)

    def test_shop_refused_and_no_template(self) -> None:
        """The reader's problems, on their files; a tool whose kind
        is not built in and has no `.kind.toml`."""
        layer: Layer = self.shop()
        drill: Path = (
            layer.root / "tools/drill/instances/15_64_in_hss_jobber_drill/"
            "15_64_in_hss_jobber_drill.toml"
        )
        tool: str = "tools/frob/instances/one/one.toml"
        path: Path = layer.root / tool
        path.parent.mkdir(parents=True)
        path.write_text(
            drill.read_text(encoding="utf-8").replace(
                'kind = "drill"', 'kind = "frob"'
            ),
            encoding="utf-8",
        )
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn((tool, "Important", "No template"), found)
        self.assertIn((tool, "Important", "Refused"), found)

    def test_origin_gone_and_notes_in_shop(self) -> None:
        """A copy whose origin is gone; a notes file in a shop."""
        layer: Layer = self.shop()
        (layer.root / "_copies.toml").write_text(
            'format = "1.0"\n\n[[copies]]\npath = "shop.toml"\n'
            'from_shop = "Gone"\nfrom_place = "/no/such/place"\n'
            'from_path = "shop.toml"\nsha256 = ""\ndate = ""\n',
            encoding="utf-8",
        )
        note: Note = Note("guide/basics.md", "", "", "words", "", "Text.")
        (layer.root / "stray.md").write_text(
            notes_text([note]), encoding="utf-8"
        )
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn(("shop.toml", "Important", "Origin gone"), found)
        self.assertIn(("stray.md", "Important", "Notes in a shop"), found)

    def test_notes(self) -> None:
        """An orphaned note (page gone), a detached one (words gone),
        and an attached one (nothing)."""
        guide: Layer = package_layers()[0]
        root: Path = self.top / "notes"
        (root / "guide").mkdir(parents=True)
        written: list[Note] = [
            Note("guide/no_such_page.md", "", "", "lost", "", "A."),
            Note("guide/basics.md", "", "", "zzz not there zzz", "", "B."),
            Note(
                "guide/basics.md",
                "easycadcam Basics",
                "",
                "loosely modeled on a typical web browser",
                "",
                "C.",
            ),
        ]
        (root / "guide/basics.md").write_text(
            notes_text(written), encoding="utf-8"
        )
        notes: Layer = Layer("notes", root, Flavor.NOTES, Mode.READ_WRITE)
        found: list[tuple[str, str, str]] = self.found([guide, notes])
        mine: list[tuple[str, str, str]] = [
            item for item in found if item[0] == "guide/basics.md"
        ]
        self.assertEqual(
            sorted(mine),
            [
                ("guide/basics.md", "Important", "Orphaned note on “lost”"),
                (
                    "guide/basics.md",
                    "Other",
                    "Detached note on “zzz not there zzz”",
                ),
            ],
        )

    def test_layer_keyed_notes(self) -> None:
        """A note keyed by its shop's layer name (`T.d~8` #j52) is
        found on that shop's page; on a page gone from it, it is
        orphaned."""
        shop: Layer = self.plain("garage")
        (shop.root / "shop.toml").write_text(
            'kind = "shop"\n', encoding="utf-8"
        )
        root: Path = self.top / "notes"
        root.mkdir()
        written: list[Note] = [
            Note("garage/README.md", "Plain", "", "Plain", "", "A."),
            Note("garage/gone.md", "", "", "lost", "", "B."),
        ]
        for key in ("garage/README.md", "garage/gone.md"):
            (root / key).parent.mkdir(parents=True, exist_ok=True)
            (root / key).write_text(
                notes_text([note for note in written if note.page == key]),
                encoding="utf-8",
            )
        notes: Layer = Layer("notes", root, Flavor.NOTES, Mode.READ_WRITE)
        found: list[tuple[str, str, str]] = self.found([shop, notes])
        self.assertNotIn(
            ("garage/README.md", "Important", "Orphaned note on “Plain”"),
            found,
        )
        self.assertIn(
            ("garage/gone.md", "Important", "Orphaned note on “lost”"),
            found,
        )

    def test_reserved_shop_name(self) -> None:
        """A shop whose directory is `guide` (any case) is Important:
        its notes would mix with the Guide's (`T.d~8` #j52)."""
        for name in ("Guide", "garage"):
            layer: Layer = self.plain(name)
            (layer.root / "shop.toml").write_text(
                'kind = "shop"\n', encoding="utf-8"
            )
            found: list[tuple[str, str, str]] = self.found([layer])
            self.assertEqual(
                (".", "Important", "Reserved name") in found,
                name == "Guide",
                name,
            )

    def test_no_schema(self) -> None:
        """A shop's `tools/` with no `SCHEMA.toml` is Other, offering
        the shipped one; with one, or with no `tooling/`, nothing
        (`T.g~6` #S2)."""
        layer: Layer = self.plain()
        (layer.root / "shop.toml").write_text(
            'kind = "shop"\n', encoding="utf-8"
        )
        (layer.root / "tools").mkdir()
        self.assertIn(
            ("tools", "Other", "No `SCHEMA.toml`"), self.found([layer])
        )
        issue: Issue = next(
            issue
            for issue in check_layers([layer], CHECKS)
            if str(issue.path) == "tools" and "SCHEMA" in issue.text
        )
        self.assertIn("example shop's `tools/SCHEMA.toml`", issue.text)
        (layer.root / "tools/SCHEMA.toml").write_text(
            'format = "1.0"\n', encoding="utf-8"
        )
        self.assertNotIn(
            "No `SCHEMA.toml`", [each[2] for each in self.found([layer])]
        )

    def test_stale_html(self) -> None:
        """A shop page whose `.html` is out of date; one up to date."""
        layer: Layer = self.plain()
        (layer.root / "shop.toml").write_text(
            'kind = "shop"\n', encoding="utf-8"
        )
        (layer.root / "tools").mkdir()
        (layer.root / "tools/README.md").write_text(
            "# Tools\n", encoding="utf-8"
        )
        path: Path
        text: str
        for path, text in docs_html.shop_html(layer.root).items():
            path.write_text(text, encoding="utf-8")
        self.assertNotIn("Stale", [item[2] for item in self.found([layer])])
        (layer.root / "tools/README.md").write_text(
            "# Tools\n\nChanged.\n", encoding="utf-8"
        )
        found: list[tuple[str, str, str]] = self.found([layer])
        self.assertIn(("tools/README.html", "Other", "Stale"), found)

        # A diagram's `.svg` too (`T.ge~4` #m56).
        place: Path = layer.root / "tools" / "_diagrams"
        place.mkdir()
        made: Path = place / "overview.diagram.toml"
        made.write_text(diagram_text(Diagram()), encoding="utf-8")
        drawing: Path = place.parent / "overview.svg"
        drawing.write_text(diagram_svg(Diagram()), encoding="utf-8")
        self.assertNotIn(
            ("tools/overview.svg", "Other", "Stale"),
            self.found([layer]),
        )
        made.write_text(
            diagram_text(Diagram(labels=[Label("New", (0.0, 0.0))])),
            encoding="utf-8",
        )
        self.assertIn(
            ("tools/overview.svg", "Other", "Stale"),
            self.found([layer]),
        )

    def test_package_has_no_important(self) -> None:
        """The package's own layers have no Important issue."""
        issues: list[Issue] = check_layers(package_layers(), CHECKS)
        important: list[str] = [
            str(issue)
            for issue in issues
            if issue.severity == Severity.IMPORTANT
        ]
        self.assertEqual(important, [])

    def test_command(self) -> None:
        """The command's status: 1 for an Important issue."""
        layer: Layer = self.plain()
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(main([str(layer.root)]), 0)
            (layer.root / "bad.toml").write_text("= x", encoding="utf-8")
            self.assertEqual(main([str(layer.root)]), 1)
        self.assertIn(
            "plain:bad.toml: Important: Unreadable", printed.getvalue()
        )

    def test_idle_filter_hints(self) -> None:
        """A filter picking nothing in the shops checked is a hint;
        in the example shop, Show tools picks its tools; filters by
        state, known in the GUI only, are never hinted (`T.g~6`
        #k50)."""
        layer: Layer = self.plain()
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(main([str(layer.root)]), 0)
        self.assertIn("Hint: the filter 'Show tools'", printed.getvalue())
        self.assertNotIn("New and Changed", printed.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            main([str(places.EXAMPLE_SHOP)])
        self.assertNotIn("'Show tools'", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
