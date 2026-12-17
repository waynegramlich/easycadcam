"""Tests for `easycadcam.program.doc_pages`: each node's page (#c48, #c49)."""

import tomllib
import unittest
from pathlib import Path

from layeredtree import doc_contents, page_states
from layeredtree.schema import Contents

from easycadcam.program import doc_pages, template_id
from easycadcam.program.item_dirs import tool_at
from easycadcam.program.shops import EXAMPLE_SHOP
from tests.scratch_dir import ScratchDirTest

SHIPPED_SHOP: Path = doc_pages.SHIPPED_SHOP


class NodePageTest(ScratchDirTest):
    """Where a node's page is."""

    def test_places(self) -> None:
        """Own page first; else its template's (`T.d~8` #L2)."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Home"\n')
        drill: Path = self.write(
            tool_at("tools", "drill", "a"), 'kind = "drill"\n'
        )
        own: Path = self.write(
            tool_at("tools", "drill", "b"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/b/README.md", "# B\n")
        rounding: Path = self.write(
            tool_at("tools", "corner_rounding_mill", "c"),
            'kind = "corner_rounding_mill"\n',
        )
        odd: Path = self.write("tools/d.toml", "x = \n")
        cases: dict[Path, Path] = {
            drill: SHIPPED_SHOP / "tools/drill/README.md",
            own: shop / "tools/drill/instances/b/README.md",
            rounding: SHIPPED_SHOP / "tools/corner_rounding_mill/README.md",
            odd: SHIPPED_SHOP / "tools/README.md",
            shop / "tools/drill": SHIPPED_SHOP / "tools/drill/README.md",
            shop / "shop.toml": SHIPPED_SHOP / "README.md",
            shop: SHIPPED_SHOP / "README.md",
            Path("/elsewhere/x.toml"): SHIPPED_SHOP / "README.md",
        }
        path: Path
        page: Path
        for path, page in cases.items():
            self.assertEqual(doc_pages.node_page(path, shop), page, path)

    def test_every_place_has_its_page(self) -> None:
        """Every place of the example shop has its page (#c48)."""
        place: Path
        for place in doc_pages.places(EXAMPLE_SHOP):
            self.assertTrue(
                (SHIPPED_SHOP / place / "README.md").is_file(), place
            )

    def test_kinds(self) -> None:
        """A kind directory by its outline; a loose kind; the top."""
        self.assertEqual(
            doc_pages.kinds_at(Path("tools/drill"), EXAMPLE_SHOP), ["drill"]
        )
        self.assertEqual(
            doc_pages.kinds_at(
                Path("tools/corner_rounding_mill"), EXAMPLE_SHOP
            ),
            ["corner_rounding_mill"],
        )
        self.assertEqual(doc_pages.kinds_at(Path("."), EXAMPLE_SHOP), ["shop"])
        self.assertEqual(
            doc_pages.kinds_at(Path("machines"), EXAMPLE_SHOP), ["machine"]
        )


class PageStateTest(ScratchDirTest):
    """What a node's document icon shows (#c61)."""

    def test_states(self) -> None:
        """Ours or the user's; written or not; the icon to match."""
        shop: Path = self.top
        drill: Path = self.write(
            tool_at("tools", "drill", "a"), 'kind = "drill"\n'
        )
        own: Path = self.write(
            tool_at("tools", "drill", "b"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/b/README.md", "# B\n\nMine.\n")
        bare: Path = self.write(
            tool_at("tools", "drill", "c"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/c/README.md", "# C\n")
        state: page_states.PageState = doc_pages.page_state(drill, shop)
        self.assertEqual(state.page, SHIPPED_SHOP / "tools/drill/README.md")
        self.assertTrue(state.ours)
        self.assertEqual(
            doc_pages.page_state(own, shop),
            page_states.PageState(
                shop / "tools/drill/instances/b/README.md", True, False
            ),
        )
        self.assertFalse(doc_pages.page_state(bare, shop).written)

    def test_icons(self) -> None:
        """Lines or a red "?"; a shut or open lock; all four differ."""
        icons: set[str] = set()
        written: bool
        ours: bool
        for written in (True, False):
            for ours in (True, False):
                svg: str = page_states.icon_svg(
                    page_states.PageState(Path("x"), written, ours)
                )
                self.assertTrue(svg.startswith("<svg "))
                self.assertEqual("#d00" in svg, not written)
                icons.add(svg)
        self.assertEqual(len(icons), 4)


class ItemPageTest(ScratchDirTest):
    """An item's own page, made from its file (#c42, #c43)."""

    def test_item_page(self) -> None:
        """Title, description, notes, values (long keys), no link up;
        an existing page is never overwritten."""
        item: Path = self.write(
            tool_at("tools", "drill", "a"),
            'kind = "drill"\nname = "Little drill"\n'
            'description = "For holes."\nnotes = "Keep sharp."\n'
            'D = "1/8 in"\nholder = ["r8", "er32"]\n',
        )
        page: Path = doc_pages.make_item_page(item)
        self.assertEqual(page, item.parent / "README.md")
        text: str = page.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Little drill\n"))
        self.assertNotIn("](", text)  # No link up (#d19, #L3).
        for wanted in (
            "For holes.",
            "## Notes\n\nKeep sharp.",
            "| `diameter` | 1/8 in |",
        ):
            self.assertIn(wanted, text)
        self.assertNotIn("| `description` |", text)
        page.write_text("# Mine\n", encoding="utf-8", newline="\n")
        doc_pages.make_item_page(item)
        self.assertEqual(page.read_text(encoding="utf-8"), "# Mine\n")
        self.assertIn(
            "| `holder` | r8, er32 |", doc_pages.item_page_text(item)
        )


class ObjectCopyTest(ScratchDirTest):
    """[Copy to my shop] copies a page's object whole (`T.d~8` #D17)."""

    def test_object_or_page(self) -> None:
        """A template's page has an object; a place's and the shop's
        do not."""
        shipped: Path = doc_pages.SHIPPED_SHOP
        vise: Path = shipped / "tooling" / "vise" / "README.md"
        self.assertEqual(doc_pages.object_of(vise), vise.parent)
        self.assertIsNone(doc_pages.object_of(shipped / "tools" / "README.md"))
        self.assertIsNone(doc_pages.object_of(shipped / "README.md"))

    def test_copy_whole_renamed(self) -> None:
        """Every file comes, those named after it renamed, each
        recorded as from the Home shop; the next is offered `_2`."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Mine"\n')
        page: Path = doc_pages.SHIPPED_SHOP / "tooling" / "vise" / "README.md"
        self.assertEqual(doc_pages.copy_name(page, shop), "vise")
        copy: Path = doc_pages.copy_page(page, shop, name="My_Vise")
        top: Path = shop / "tooling" / "My_Vise"
        self.assertEqual(copy, top / "README.md")
        self.assertTrue((top / "My_Vise.assembly.toml").is_file())
        self.assertTrue((top / "vise_jaw.mechdraw.toml").is_file())
        self.assertFalse((top / "vise.assembly.toml").exists())
        record: dict[str, object] = tomllib.loads(
            (shop / "_copies.toml").read_text()
        )
        copies: list[dict[str, str]] = record["copies"]  # type: ignore[assignment]
        by_path: dict[str, dict[str, str]] = {c["path"]: c for c in copies}
        moved: dict[str, str] = by_path[
            "tooling/My_Vise/My_Vise.assembly.toml"
        ]
        self.assertEqual(moved["from_shop"], "Home shop")
        self.assertEqual(moved["from_path"], "tooling/vise/vise.assembly.toml")

        # Not twice, under any name; nor its tools (#D18).
        self.assertIn(
            "already, as My_Vise", doc_pages.copy_problem(page, shop, "v2")
        )
        self.assertFalse((top / "instances").exists())

    def test_names_checked(self) -> None:
        """A bad or taken name is refused, case ignored; the next free
        one offered (#D16)."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Mine"\n')
        self.write("tooling/VISE/README.md", "# Mine\n")
        page: Path = doc_pages.SHIPPED_SHOP / "tooling" / "vise" / "README.md"
        self.assertIn("taken", doc_pages.copy_problem(page, shop, "vise"))
        self.assertEqual(doc_pages.copy_name(page, shop), "vise_2")
        self.assertIn("start or end", doc_pages.copy_problem(page, shop, "_v"))

    def test_kind_variant(self) -> None:
        """A kind's template copies renamed as a variant of its kind:
        its files keep `kind = "drill"`, `instances/` empty, nothing
        left aside (#d79)."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Mine"\n')
        page: Path = doc_pages.SHIPPED_SHOP / "tools" / "drill" / "README.md"
        doc_pages.copy_page(page, shop, name="d2")
        top: Path = shop / "tools" / "d2"
        self.assertIn('kind = "drill"', (top / "d2.kind.toml").read_text())
        self.assertEqual(list((top / "instances").iterdir()), [])
        self.assertEqual(
            template_id.template_hash(top),
            template_id.template_hash(page.parent),
        )
        self.assertEqual([path.name for path in top.parent.iterdir()], ["d2"])

    def test_page_onto_same_template(self) -> None:
        """Our page alone goes onto the same template only, under any
        name: by hash, else asking the same of its tools; refused in
        words, never bare letters (`T.d~8` #S10, was #D19)."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Mine"\n')
        page: Path = doc_pages.SHIPPED_SHOP / "tools" / "drill" / "README.md"
        own: Path = shop / "tools" / "my_drill"
        own.mkdir(parents=True)
        for path in page.parent.glob("drill.*.toml"):
            (own / path.name.replace("drill", "my_drill", 1)).write_bytes(
                path.read_bytes()
            )
        self.assertEqual(doc_pages.copy_problem(page, shop), "")
        self.assertEqual(doc_pages.copy_page(page, shop), own / "README.md")
        (own / "README.md").unlink()

        # A changed drawing, the same letters and fields: it fits.
        outline: Path = own / "my_drill.mechdraw.toml"
        text: str = outline.read_text(encoding="utf-8")
        outline.write_text(
            text.replace('default = "1/4 in"', 'default = "3/8 in"', 1),
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(doc_pages.copy_problem(page, shop), "")

        # Another letter: it does not, said in words.
        outline.write_text(
            text + '\n[letters.XX]\nkey = "extra"\n',
            encoding="utf-8",
            newline="\n",
        )
        problem: str = doc_pages.copy_problem(page, shop)
        self.assertIn("dimension options differ", problem)
        self.assertNotIn("XX", problem)

    def test_page_alone(self) -> None:
        """With no name, the page alone is copied, as before."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Mine"\n')
        page: Path = doc_pages.SHIPPED_SHOP / "tooling" / "vise" / "README.md"
        copy: Path = doc_pages.copy_page(page, shop)
        self.assertEqual(copy, shop / "tooling" / "vise" / "README.md")
        self.assertEqual(
            sorted(path.name for path in copy.parent.iterdir()), ["README.md"]
        )


class GeneratedTest(unittest.TestCase):
    """The generated part, and whether a page is written."""

    def test_made_again(self) -> None:
        """Added at the end, then replaced in place."""
        text: str = doc_pages.with_generated("# Drills\n\nMine.\n", ["drill"])
        self.assertTrue(text.startswith("# Drills\n\nMine.\n\n"))
        self.assertIn("| `diameter` | D | yes |", text)
        again: str = doc_pages.with_generated(
            text.replace("| `diameter` |", "| `old` |"), ["drill"]
        )
        self.assertEqual(again, text)
        self.assertEqual(doc_pages.with_generated("# X\n", []), "# X\n")

    def test_written(self) -> None:
        """Only hand text outside the title and generated parts."""
        stub: str = doc_pages.with_generated("# Drills\n", ["drill"])
        listed: str = doc_contents.with_contents(
            SHIPPED_SHOP / "tools/README.md",
            "# Tools\n",
            Contents(enable=True),
        )[0]
        self.assertFalse(page_states.is_written(stub))
        self.assertFalse(page_states.is_written(listed))
        self.assertFalse(page_states.is_written("# T\n\n<!-- a note -->\n"))
        self.assertTrue(page_states.is_written(stub + "\nMine.\n"))
        self.assertTrue(page_states.is_written("Mine.\n# T\n"))


if __name__ == "__main__":
    unittest.main()
